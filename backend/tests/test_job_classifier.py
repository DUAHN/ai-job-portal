"""Kiểm thử mô hình nhóm nghề của tin tuyển dụng và cách bộ lọc dùng nó.

Dùng mô hình giả huấn luyện ngay trong test với ba nhóm nghề: it, finance và
logistics (nhóm không có ngành CV tương ứng). Mô hình ngành của CV là mô hình
giả trong tests/industry_fakes.py (ACCOUNTANT, CHEF, INFORMATION-TECHNOLOGY).
"""

import random
from types import SimpleNamespace

import joblib
import pytest
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sqlalchemy import select

from app import config, explanation_service, industry_features, job_classifier
from app.industry_filter import job_cv_labels, keeps_job
from app.industry_labels import labels_in_groups
from app.models import JobClassification
from tests.helpers import build_pdf_bytes, create_candidate, create_employer, create_job
from tests.industry_fakes import (
    FAKE_MODEL_NAME,
    enable_fake_classifier,
    fake_cv_text,
    install_fake_encoder,
)


IT = "INFORMATION-TECHNOLOGY"
LOGISTICS_WORDS = ["kho", "vanchuyen", "giaohang", "xetai", "tonkho"]


def logistics_text(seed: int, words: int = 40) -> str:
    generator = random.Random(f"logistics-{seed}")

    return "\n".join(
        " ".join(generator.choice(LOGISTICS_WORDS) for _ in range(8))
        for _ in range(words // 8)
    )


# Văn bản giả của một nhóm nghề.
def domain_text(domain: str, seed: int) -> str:
    if domain == "it":
        return fake_cv_text(IT, words=40, seed=seed)

    if domain == "finance":
        return fake_cv_text("ACCOUNTANT", words=40, seed=seed)

    return logistics_text(seed)


def job_model_info(**overrides) -> dict:
    info = {
        "format_version": job_classifier.MODEL_FORMAT_VERSION,
        "config": "embedding-logreg",
        "embedding_model": FAKE_MODEL_NAME,
        "words_per_chunk": industry_features.WORDS_PER_CHUNK,
        "max_chunks": industry_features.MAX_CHUNKS,
        "labels": ["finance", "it", "logistics"],
    }
    info.update(overrides)

    return info


# Huấn luyện mô hình nhóm nghề giả, lưu ra file và bật trong cấu hình.
def enable_fake_job_model(tmp_path, monkeypatch, **info_overrides):
    install_fake_encoder(monkeypatch)
    texts, labels = [], []

    for domain in ("it", "finance", "logistics"):
        for seed in range(10):
            texts.append(domain_text(domain, seed))
            labels.append(domain)

    pipeline = Pipeline([("classifier", LogisticRegression(C=10.0, max_iter=2000))])
    pipeline.fit(industry_features.embed_documents(texts), labels)

    path = tmp_path / "models" / "job_classifier.joblib"
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"info": job_model_info(**info_overrides), "pipeline": pipeline}, path)

    monkeypatch.setattr(config, "JOB_MODEL_PATH", path)
    monkeypatch.setattr(config, "JOB_CLASSIFIER_ENABLED", True)
    job_classifier.reset_classifier_cache()

    return path


# ---- Nạp và dự đoán ----


def test_disabled_by_default_in_tests():
    assert job_classifier.load_classifier() is None
    assert job_classifier.classify_texts(["bat ky"]) == [None]


def test_loads_model_and_names_it_with_prefix(tmp_path, monkeypatch):
    enable_fake_job_model(tmp_path, monkeypatch)

    loaded = job_classifier.load_classifier()

    assert loaded.name == "job-embedding-logreg-v1"
    assert job_classifier.is_job_model_name(loaded.name) is True
    assert job_classifier.is_job_model_name("embedding-logreg-v1") is False
    assert job_classifier.is_job_model_name(None) is False


def test_missing_file_means_unavailable(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "JOB_MODEL_PATH", tmp_path / "khong-co.joblib")
    monkeypatch.setattr(config, "JOB_CLASSIFIER_ENABLED", True)

    assert job_classifier.is_available() is False


def test_broken_file_means_unavailable(tmp_path, monkeypatch):
    path = tmp_path / "hong.joblib"
    path.write_bytes(b"khong phai joblib")
    monkeypatch.setattr(config, "JOB_MODEL_PATH", path)
    monkeypatch.setattr(config, "JOB_CLASSIFIER_ENABLED", True)

    assert job_classifier.is_available() is False


@pytest.mark.parametrize(
    "overrides",
    [
        {"format_version": 99},
        {"embedding_model": "mo-hinh-khac"},
        {"words_per_chunk": 999},
        {"max_chunks": 999},
    ],
)
def test_incompatible_model_is_not_used(tmp_path, monkeypatch, overrides):
    enable_fake_job_model(tmp_path, monkeypatch, **overrides)

    assert job_classifier.load_classifier() is None


def test_classify_texts_returns_domains(tmp_path, monkeypatch):
    enable_fake_job_model(tmp_path, monkeypatch)

    results = job_classifier.classify_texts([
        domain_text("it", 100),
        "qua ngan",
        domain_text("logistics", 100),
    ])

    assert results[0]["label"] == "it"
    assert results[1] is None
    assert results[2]["label"] == "logistics"
    assert len(results[0]["top_labels"]) == 3
    assert results[0]["model_name"] == "job-embedding-logreg-v1"


def test_classify_texts_returns_none_when_model_fails(tmp_path, monkeypatch):
    enable_fake_job_model(tmp_path, monkeypatch)
    monkeypatch.setattr(industry_features, "embed_documents", lambda texts: None)

    assert job_classifier.classify_texts([domain_text("it", 1)]) == [None]


# ---- Quy tắc lọc ----


def classification(model_name, labels):
    return JobClassification(
        job_id=1,
        label=labels[0],
        confidence=0.9,
        top_labels=[{"label": label, "confidence": 0.1} for label in labels],
        model_name=model_name,
    )


def test_job_cv_labels_maps_domains_to_cv_labels():
    item = classification("job-embedding-svm-v1", ["it", "finance", "hr_legal"])

    assert job_cv_labels(item, 1) == labels_in_groups({"it", "data"})
    assert job_cv_labels(item, 2) == labels_in_groups({"it", "data", "finance"})


def test_domain_without_cv_labels_means_always_keep():
    item = classification("job-embedding-svm-v1", ["it", "logistics"])

    assert job_cv_labels(item, 2) is None
    assert keeps_job(None, {"FOOD-AND-BEVERAGES"}) is True


def test_old_cv_model_labels_are_used_as_they_are():
    item = classification("embedding-logreg-v1", [IT, "FOOD-AND-BEVERAGES"])

    # Nhãn của mô hình CV được mở rộng ra cả nhóm cha của chúng.
    assert job_cv_labels(item, 2) == labels_in_groups({"it", "food"})
    assert keeps_job({IT, "FOOD-AND-BEVERAGES"}, {"ACCOUNTANT"}) is False
    assert keeps_job({IT, "FOOD-AND-BEVERAGES"}, {"FOOD-AND-BEVERAGES"}) is True


# ---- Bộ lọc qua API ----


@pytest.fixture()
def both_models(tmp_path, monkeypatch):
    enable_fake_classifier(tmp_path, monkeypatch)
    enable_fake_job_model(tmp_path, monkeypatch)
    monkeypatch.setattr(config, "INDUSTRY_FILTER_TOP_LABELS", 1)
    monkeypatch.setattr(config, "INDUSTRY_FILTER_MIN_JOBS", 1)


def create_jobs(client):
    employer = create_employer(client, "ntd@example.com")
    ids = {}

    for domain in ("it", "finance", "logistics"):
        ids[domain] = create_job(
            client,
            employer,
            title=f"Tin {domain}",
            description=domain_text(domain, 50),
            requirements="Yeu cau ung vien",
        )

    return ids


def upload_it_cv(client):
    headers = create_candidate(client, "uv@example.com")
    response = client.post(
        "/candidate/cv",
        files={"file": ("cv.pdf", build_pdf_bytes(fake_cv_text(IT, words=48, seed=100)), "application/pdf")},
        headers=headers,
    )

    assert response.status_code == 201, response.text

    return headers


def recommended_ids(client, headers) -> set[int]:
    body = client.get("/candidate/job-recommendations", headers=headers).json()

    assert body["industry_filter"]["applied"] is True

    return {item["job_id"] for item in body["items"]}


def test_filter_uses_job_domains(client, session_factory, both_models):
    ids = create_jobs(client)
    headers = upload_it_cv(client)

    kept = recommended_ids(client, headers)

    # Tin CNTT khớp CV CNTT; tin tài chính bị loại; tin logistics không có ngành
    # CV tương ứng nên luôn được giữ.
    assert kept == {ids["it"], ids["logistics"]}

    with session_factory() as database_session:
        saved = {
            item.job_id: item
            for item in database_session.scalars(select(JobClassification))
        }

    assert saved[ids["finance"]].label == "finance"
    assert all(item.model_name.startswith("job-") for item in saved.values())


def test_without_job_model_the_cv_model_is_used(client, session_factory, tmp_path, monkeypatch):
    enable_fake_classifier(tmp_path, monkeypatch)
    monkeypatch.setattr(config, "INDUSTRY_FILTER_TOP_LABELS", 1)
    monkeypatch.setattr(config, "INDUSTRY_FILTER_MIN_JOBS", 1)
    ids = create_jobs(client)
    headers = upload_it_cv(client)

    kept = recommended_ids(client, headers)

    assert ids["it"] in kept
    assert ids["finance"] not in kept

    with session_factory() as database_session:
        names = {item.model_name for item in database_session.scalars(select(JobClassification))}

    assert names and not any(name.startswith("job-") for name in names)


def test_jobs_are_reclassified_when_job_model_is_added(client, session_factory, tmp_path, monkeypatch):
    enable_fake_classifier(tmp_path, monkeypatch)
    monkeypatch.setattr(config, "INDUSTRY_FILTER_TOP_LABELS", 1)
    monkeypatch.setattr(config, "INDUSTRY_FILTER_MIN_JOBS", 1)
    ids = create_jobs(client)
    headers = upload_it_cv(client)
    recommended_ids(client, headers)

    enable_fake_job_model(tmp_path, monkeypatch)
    response = client.post("/candidate/job-recommendations", headers=headers)

    assert response.status_code == 200, response.text

    with session_factory() as database_session:
        saved = {
            item.job_id: item
            for item in database_session.scalars(select(JobClassification))
        }

    assert saved[ids["logistics"]].label == "logistics"
    assert len(saved) == 3


# ---- Lời giải thích ----


class FakeSession:
    def __init__(self, item):
        self.item = item

    def scalar(self, _query):
        return self.item


def test_explanation_shows_domain_name_for_job_model():
    item = classification("job-embedding-svm-v1", ["finance"])

    name = explanation_service.get_job_industry(SimpleNamespace(id=1), FakeSession(item))

    assert name == "Tài chính, kế toán, ngân hàng, bảo hiểm"


def test_explanation_shows_cv_label_name_for_old_model():
    item = classification("embedding-logreg-v1", ["ACCOUNTANT"])

    name = explanation_service.get_job_industry(SimpleNamespace(id=1), FakeSession(item))

    assert name == "Kế toán"
    assert explanation_service.get_job_industry(SimpleNamespace(id=1), FakeSession(None)) is None
