"""Kiểm thử việc lọc tin tuyển dụng theo nhóm ngành trước khi chấm điểm.

Dùng mô hình giả trong tests/industry_fakes.py với ba ngành: ACCOUNTANT,
CHEF, INFORMATION-TECHNOLOGY. CV và tin tuyển dụng đều là văn bản giả.
"""

import pytest
from sqlalchemy import select

from app import config, industry_classifier
from app.models import CVClassification, JobClassification, JobMatch
from tests.helpers import (
    build_pdf_bytes,
    create_candidate,
    create_employer,
    create_job,
)
from tests.industry_fakes import enable_fake_classifier, fake_cv_text


IT = "INFORMATION-TECHNOLOGY"


def upload_cv(client, headers, label: str = IT):
    response = client.post(
        "/candidate/cv",
        files={
            "file": (
                "cv.pdf",
                build_pdf_bytes(fake_cv_text(label, words=48, seed=100)),
                "application/pdf",
            )
        },
        headers=headers,
    )

    assert response.status_code == 201, response.text

    return response.json()["id"]


# Tạo một tin tuyển dụng có nội dung thuộc một ngành giả.
def create_job_of(client, headers, label: str, seed: int, title: str = "") -> int:
    return create_job(
        client,
        headers,
        title=title or f"Tin {label} {seed}",
        description=fake_cv_text(label, words=40, seed=seed),
        requirements="Yeu cau ung vien",
    )


def read_recommendations(client, headers):
    response = client.get("/candidate/job-recommendations", headers=headers)

    assert response.status_code == 200, response.text

    return response.json()


def count_rows(session_factory, model) -> int:
    with session_factory() as database_session:
        return len(list(database_session.scalars(select(model))))


@pytest.fixture()
def fake_classifier(tmp_path, monkeypatch):
    enable_fake_classifier(tmp_path, monkeypatch)
    # Mô hình giả chỉ có ba ngành nên top-2 gần như luôn trùng nhau. Các test
    # về API so theo 1 ngành cho dễ kiểm tra; quy tắc top-2 có test riêng.
    monkeypatch.setattr(config, "INDUSTRY_FILTER_TOP_LABELS", 1)
    monkeypatch.setattr(config, "INDUSTRY_FILTER_MIN_JOBS", 1)


@pytest.fixture()
def employer(client):
    return create_employer(client, "ntd@example.com")


# ---- Không lọc ----

def test_without_model_all_jobs_are_recommended(client, employer):
    create_job_of(client, employer, IT, 1)
    create_job_of(client, employer, "FOOD-AND-BEVERAGES", 2)
    headers = create_candidate(client, "uv@example.com")
    upload_cv(client, headers)

    body = read_recommendations(client, headers)

    assert body["total"] == 2
    assert body["industry_filter"]["applied"] is False
    assert body["industry_filter"]["reason"] == "no_classification"
    assert body["industry_filter"]["kept_jobs"] == 2


def test_low_confidence_does_not_filter(
    client,
    employer,
    fake_classifier,
    monkeypatch,
):
    monkeypatch.setattr(config, "INDUSTRY_FILTER_MIN_CONFIDENCE", 0.999)
    # Tổng xác suất không thể vượt 1 nên không ngành nào đủ để lọc.
    monkeypatch.setattr(config, "INDUSTRY_FILTER_CUMULATIVE_PROB", 1.5)
    create_job_of(client, employer, IT, 1)
    create_job_of(client, employer, "FOOD-AND-BEVERAGES", 2)
    headers = create_candidate(client, "uv@example.com")
    upload_cv(client, headers)

    body = read_recommendations(client, headers)

    assert body["total"] == 2
    assert body["industry_filter"]["reason"] == "low_confidence"
    assert body["industry_filter"]["labels"][0]["label"] == IT


def set_cv_top_labels(session_factory, cv_id: int, confidence: float, top: list[tuple[str, float]]):
    with session_factory() as database_session:
        cv_class = database_session.scalar(
            select(CVClassification).where(CVClassification.cv_id == cv_id)
        )
        cv_class.confidence = confidence
        cv_class.top_labels = [
            {"label": label, "confidence": value} for label, value in top
        ]
        database_session.commit()


# CV độ tin cậy thấp: lấy các ngành đầu cho tới khi tổng xác suất đạt ngưỡng.
def test_low_confidence_filters_by_cumulative_probability(
    client,
    session_factory,
    employer,
    fake_classifier,
    monkeypatch,
):
    monkeypatch.setattr(config, "INDUSTRY_FILTER_CUMULATIVE_PROB", 0.8)
    it_job = create_job_of(client, employer, IT, 1)
    accountant_job = create_job_of(client, employer, "ACCOUNTANT", 2)
    create_job_of(client, employer, "FOOD-AND-BEVERAGES", 3)
    headers = create_candidate(client, "uv@example.com")
    cv_id = upload_cv(client, headers)

    # 0,45 + 0,35 = 0,8: hai ngành đầu đủ, ngành thứ ba không dùng.
    set_cv_top_labels(
        session_factory,
        cv_id,
        0.45,
        [(IT, 0.45), ("ACCOUNTANT", 0.35), ("FOOD-AND-BEVERAGES", 0.2)],
    )
    body = client.post("/candidate/job-recommendations", headers=headers).json()

    assert body["industry_filter"]["applied"] is True
    assert body["industry_filter"]["reason"] == "applied"
    assert [item["label"] for item in body["industry_filter"]["labels"]] == [
        IT,
        "ACCOUNTANT",
    ]
    assert {item["job_id"] for item in body["items"]} == {it_job, accountant_job}


def test_cumulative_probability_not_reached_does_not_filter(
    client,
    session_factory,
    employer,
    fake_classifier,
    monkeypatch,
):
    monkeypatch.setattr(config, "INDUSTRY_FILTER_CUMULATIVE_PROB", 0.8)
    monkeypatch.setattr(config, "INDUSTRY_FILTER_MAX_LABELS", 2)
    create_job_of(client, employer, IT, 1)
    create_job_of(client, employer, "FOOD-AND-BEVERAGES", 2)
    headers = create_candidate(client, "uv@example.com")
    cv_id = upload_cv(client, headers)

    # Hai ngành đầu mới được 0,7 nên chưa đủ, dù ngành thứ ba sẽ đủ.
    set_cv_top_labels(
        session_factory,
        cv_id,
        0.4,
        [(IT, 0.4), ("ACCOUNTANT", 0.3), ("FOOD-AND-BEVERAGES", 0.3)],
    )
    body = client.post("/candidate/job-recommendations", headers=headers).json()

    assert body["industry_filter"]["applied"] is False
    assert body["industry_filter"]["reason"] == "low_confidence"
    assert body["total"] == 2


def test_confident_cv_still_uses_top_labels_only(
    client,
    session_factory,
    employer,
    fake_classifier,
    monkeypatch,
):
    monkeypatch.setattr(config, "INDUSTRY_FILTER_TOP_LABELS", 1)
    it_job = create_job_of(client, employer, IT, 1)
    create_job_of(client, employer, "ACCOUNTANT", 2)
    headers = create_candidate(client, "uv@example.com")
    cv_id = upload_cv(client, headers)

    set_cv_top_labels(session_factory, cv_id, 0.6, [(IT, 0.6), ("ACCOUNTANT", 0.4)])
    body = client.post("/candidate/job-recommendations", headers=headers).json()

    assert [item["job_id"] for item in body["items"]] == [it_job]
    assert [item["label"] for item in body["industry_filter"]["labels"]] == [IT]


def test_too_few_jobs_after_filter_does_not_filter(
    client,
    employer,
    fake_classifier,
    monkeypatch,
):
    monkeypatch.setattr(config, "INDUSTRY_FILTER_MIN_JOBS", 3)
    create_job_of(client, employer, IT, 1)
    create_job_of(client, employer, "FOOD-AND-BEVERAGES", 2)
    create_job_of(client, employer, "ACCOUNTANT", 3)
    headers = create_candidate(client, "uv@example.com")
    upload_cv(client, headers)

    body = read_recommendations(client, headers)

    assert body["total"] == 3
    assert body["industry_filter"]["applied"] is False
    assert body["industry_filter"]["reason"] == "too_few_jobs"


# ---- Có lọc ----

def test_only_matching_industry_is_scored_and_recommended(
    client,
    session_factory,
    employer,
    fake_classifier,
):
    it_jobs = {
        create_job_of(client, employer, IT, 1),
        create_job_of(client, employer, IT, 2),
    }
    create_job_of(client, employer, "FOOD-AND-BEVERAGES", 3)
    create_job_of(client, employer, "ACCOUNTANT", 4)
    headers = create_candidate(client, "uv@example.com")
    upload_cv(client, headers)

    body = read_recommendations(client, headers)

    assert {item["job_id"] for item in body["items"]} == it_jobs
    assert body["industry_filter"] == {
        "applied": True,
        "reason": "applied",
        "labels": [{"label": IT, "label_name": "Công nghệ thông tin"}],
        "total_jobs": 4,
        "kept_jobs": 2,
    }
    # Tin khác ngành không bị chấm điểm, đỡ tốn thời gian.
    assert count_rows(session_factory, JobMatch) == 2
    # Mọi tin đều được phân loại và lưu lại.
    assert count_rows(session_factory, JobClassification) == 4


def test_job_with_too_little_text_is_kept(client, employer, fake_classifier):
    create_job_of(client, employer, IT, 1)
    short_job = create_job(
        client,
        employer,
        title="Tin ngan",
        description="Mo ta ngan",
        requirements="Yeu cau",
    )
    create_job_of(client, employer, "FOOD-AND-BEVERAGES", 2)
    headers = create_candidate(client, "uv@example.com")
    upload_cv(client, headers)

    body = read_recommendations(client, headers)
    job_ids = {item["job_id"] for item in body["items"]}

    assert short_job in job_ids
    assert body["industry_filter"]["kept_jobs"] == 2


def test_refresh_keeps_filter(client, employer, fake_classifier):
    it_job = create_job_of(client, employer, IT, 1)
    create_job_of(client, employer, "FOOD-AND-BEVERAGES", 2)
    headers = create_candidate(client, "uv@example.com")
    upload_cv(client, headers)

    response = client.post("/candidate/job-recommendations", headers=headers)

    assert response.status_code == 200
    assert [item["job_id"] for item in response.json()["items"]] == [it_job]


# Tin khác ngành ứng viên tự mở xem vẫn có điểm, nhưng không lọt vào đề xuất.
def test_viewed_other_industry_job_stays_out_of_recommendations(
    client,
    employer,
    fake_classifier,
):
    it_job = create_job_of(client, employer, IT, 1)
    chef_job = create_job_of(client, employer, "FOOD-AND-BEVERAGES", 2)
    headers = create_candidate(client, "uv@example.com")
    upload_cv(client, headers)

    match_response = client.get(
        f"/candidate/jobs/{chef_job}/match",
        headers=headers,
    )
    body = read_recommendations(client, headers)

    assert match_response.status_code == 200
    assert [item["job_id"] for item in body["items"]] == [it_job]


def test_new_cv_of_other_industry_changes_recommendations(
    client,
    employer,
    fake_classifier,
):
    create_job_of(client, employer, IT, 1)
    chef_job = create_job_of(client, employer, "FOOD-AND-BEVERAGES", 2)
    headers = create_candidate(client, "uv@example.com")
    upload_cv(client, headers)
    upload_cv(client, headers, label="FOOD-AND-BEVERAGES")

    body = read_recommendations(client, headers)

    assert [item["job_id"] for item in body["items"]] == [chef_job]


# ---- Nhóm ngành của tin ----

def test_job_classifications_are_reused(
    client,
    employer,
    fake_classifier,
    monkeypatch,
):
    create_job_of(client, employer, IT, 1)
    create_job_of(client, employer, "FOOD-AND-BEVERAGES", 2)
    headers = create_candidate(client, "uv@example.com")
    upload_cv(client, headers)

    calls: list[int] = []
    original = industry_classifier.classify_vectors

    def spy(vectors):
        calls.append(len(vectors))
        return original(vectors)

    monkeypatch.setattr(industry_classifier, "classify_vectors", spy)
    read_recommendations(client, headers)
    read_recommendations(client, headers)

    assert calls == []


# Phân loại tin và chấm điểm ngữ nghĩa dùng chung vector lưu của tin: mỗi tin
# chỉ bị sinh vector một lần, lần phân loại không sinh lại.
def test_job_classification_shares_stored_vectors(
    client,
    session_factory,
    employer,
    fake_classifier,
    monkeypatch,
):
    from app import industry_features, job_embeddings
    from app.models import Job, JobEmbedding

    for label, seed in ((IT, 1), ("FOOD-AND-BEVERAGES", 2)):
        create_job_of(client, employer, label, seed)

    with session_factory() as database_session:
        job_texts = [
            job_embeddings.job_text(job)
            for job in database_session.scalars(select(Job))
        ]

    embedded: list[str] = []
    original = industry_features.embed_documents

    def spy(texts):
        embedded.extend(text for text in texts if text in job_texts)
        return original(texts)

    monkeypatch.setattr(industry_features, "embed_documents", spy)
    headers = create_candidate(client, "uv@example.com")
    upload_cv(client, headers)

    # Mỗi tin được sinh vector đúng một lần dù vừa phân loại vừa chấm điểm.
    assert sorted(embedded) == sorted(job_texts)
    assert count_rows(session_factory, JobEmbedding) == 2
    assert count_rows(session_factory, JobClassification) == 2


def test_editing_job_reclassifies_it(
    client,
    session_factory,
    employer,
    fake_classifier,
):
    it_job = create_job_of(client, employer, IT, 1)
    chef_job = create_job_of(client, employer, "FOOD-AND-BEVERAGES", 2)
    headers = create_candidate(client, "uv@example.com")
    upload_cv(client, headers)

    response = client.put(
        f"/employer/jobs/{chef_job}",
        json={
            "title": "Lap trinh vien",
            "description": fake_cv_text(IT, words=40, seed=9),
            "requirements": "Yeu cau ung vien",
            "location": None,
            "employment_type": None,
            "is_active": True,
        },
        headers=employer,
    )
    assert response.status_code == 200, response.text

    client.post("/candidate/job-recommendations", headers=headers)
    body = read_recommendations(client, headers)

    assert {item["job_id"] for item in body["items"]} == {it_job, chef_job}

    with session_factory() as database_session:
        saved = database_session.scalar(
            select(JobClassification).where(
                JobClassification.job_id == chef_job
            )
        )
        assert saved.label == IT


def test_job_classified_by_old_model_is_reclassified(
    client,
    session_factory,
    employer,
    fake_classifier,
):
    job_id = create_job_of(client, employer, IT, 1)
    headers = create_candidate(client, "uv@example.com")
    upload_cv(client, headers)

    with session_factory() as database_session:
        saved = database_session.scalar(select(JobClassification))
        saved.model_name = "old-model-v0"
        database_session.commit()

    read_recommendations(client, headers)

    with session_factory() as database_session:
        saved = database_session.scalar(
            select(JobClassification).where(JobClassification.job_id == job_id)
        )
        assert saved.model_name == "embedding-logreg-v1"
        assert count_rows(session_factory, JobClassification) == 1


# CV đã có nhóm ngành nhưng mô hình không còn dùng được thì không lọc.
def test_model_unavailable_does_not_filter(
    client,
    session_factory,
    employer,
    fake_classifier,
    monkeypatch,
):
    create_job_of(client, employer, IT, 1)
    create_job_of(client, employer, "FOOD-AND-BEVERAGES", 2)
    headers = create_candidate(client, "uv@example.com")
    upload_cv(client, headers)
    assert count_rows(session_factory, CVClassification) == 1

    monkeypatch.setattr(config, "INDUSTRY_CLASSIFIER_ENABLED", False)
    industry_classifier.reset_classifier_cache()

    # Làm mới gợi ý để chấm lại toàn bộ tin khi không còn lọc.
    body = client.post(
        "/candidate/job-recommendations",
        headers=headers,
    ).json()

    assert body["industry_filter"]["reason"] == "model_unavailable"
    assert body["total"] == 2


# ---- Quy tắc top-2 ----

def test_top_two_labels_overlap_is_enough(
    client,
    session_factory,
    employer,
    fake_classifier,
    monkeypatch,
):
    monkeypatch.setattr(config, "INDUSTRY_FILTER_TOP_LABELS", 2)
    kept_by_first = create_job_of(client, employer, IT, 1)
    kept_by_second = create_job_of(client, employer, "ACCOUNTANT", 2)
    dropped = create_job_of(client, employer, "FOOD-AND-BEVERAGES", 3)
    headers = create_candidate(client, "uv@example.com")
    cv_id = upload_cv(client, headers)

    # Gán sẵn nhóm ngành để kiểm soát chính xác top-2 của CV và từng tin.
    def scores(first, second, third):
        return [
            {"label": first, "confidence": 0.6},
            {"label": second, "confidence": 0.3},
            {"label": third, "confidence": 0.1},
        ]

    with session_factory() as database_session:
        cv_class = database_session.scalar(
            select(CVClassification).where(CVClassification.cv_id == cv_id)
        )
        cv_class.confidence = 0.6
        cv_class.top_labels = scores(IT, "HR", "FOOD-AND-BEVERAGES")

        for job_id, top in [
            (kept_by_first, scores(IT, "SALES", "HR")),
            (kept_by_second, scores("ACCOUNTANT", "HR", IT)),
            (dropped, scores("FOOD-AND-BEVERAGES", "SALES", "HR")),
        ]:
            job_class = database_session.scalar(
                select(JobClassification).where(
                    JobClassification.job_id == job_id
                )
            )
            job_class.top_labels = top

        database_session.commit()

    response = client.post("/candidate/job-recommendations", headers=headers)
    body = response.json()

    assert {item["job_id"] for item in body["items"]} == {
        kept_by_first,
        kept_by_second,
    }
    assert [item["label"] for item in body["industry_filter"]["labels"]] == [
        IT,
        "HR",
    ]
