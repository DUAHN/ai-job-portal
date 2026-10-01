"""Kiểm thử phần dự đoán nhóm ngành của CV và API phân loại.

Dùng mô hình giả trong tests/industry_fakes.py: không tải Sentence
Transformers, không đọc file mô hình thật, không dùng CV thật.
"""

import pytest
from sqlalchemy import select

from app import config, embedding, industry_classifier
from app.models import CVClassification
from tests.helpers import (
    build_pdf_bytes,
    build_pdf_without_text_bytes,
    create_candidate,
    create_employer,
    register_and_login,
)
from tests.industry_fakes import (
    enable_fake_classifier,
    fake_cv_text,
    install_fake_encoder,
)


def upload_cv(client, headers, text: str | None = None, content=None):
    if content is None:
        content = build_pdf_bytes(text or fake_cv_text("INFORMATION-TECHNOLOGY"))

    return client.post(
        "/candidate/cv",
        files={"file": ("cv.pdf", content, "application/pdf")},
        headers=headers,
    )


def count_classifications(session_factory) -> int:
    with session_factory() as database_session:
        return len(list(database_session.scalars(select(CVClassification))))


@pytest.fixture()
def fake_classifier(tmp_path, monkeypatch):
    return enable_fake_classifier(tmp_path, monkeypatch)


# ---- Module dự đoán ----

def test_classify_text_returns_label_confidence_and_top_labels(fake_classifier):
    result = industry_classifier.classify_text(fake_cv_text("FOOD-AND-BEVERAGES", seed=99))

    assert result["label"] == "FOOD-AND-BEVERAGES"
    assert 0.0 < result["confidence"] <= 1.0
    assert result["model_name"] == "embedding-logreg-v1"

    top = result["top_labels"]
    assert len(top) == 3
    assert top[0] == {"label": "FOOD-AND-BEVERAGES", "confidence": result["confidence"]}
    assert [item["confidence"] for item in top] == sorted(
        (item["confidence"] for item in top),
        reverse=True,
    )


def test_classify_texts_keeps_order_and_skips_short_text(fake_classifier):
    results = industry_classifier.classify_texts([
        fake_cv_text("ACCOUNTANT", seed=50),
        "quá ít chữ",
        None,
        fake_cv_text("INFORMATION-TECHNOLOGY", seed=51),
    ])

    assert results[0]["label"] == "ACCOUNTANT"
    assert results[1] is None
    assert results[2] is None
    assert results[3]["label"] == "INFORMATION-TECHNOLOGY"


def test_classifier_is_disabled_by_setting(fake_classifier, monkeypatch):
    monkeypatch.setattr(config, "INDUSTRY_CLASSIFIER_ENABLED", False)
    industry_classifier.reset_classifier_cache()

    assert not industry_classifier.is_available()
    assert industry_classifier.classify_text(fake_cv_text("FOOD-AND-BEVERAGES")) is None


def test_missing_model_file(tmp_path, monkeypatch):
    install_fake_encoder(monkeypatch)
    monkeypatch.setattr(config, "INDUSTRY_MODEL_PATH", tmp_path / "none.joblib")
    monkeypatch.setattr(config, "INDUSTRY_CLASSIFIER_ENABLED", True)

    assert not industry_classifier.is_available()


def test_broken_model_file(tmp_path, monkeypatch):
    install_fake_encoder(monkeypatch)
    path = tmp_path / "broken.joblib"
    path.write_bytes(b"not a model")
    monkeypatch.setattr(config, "INDUSTRY_MODEL_PATH", path)
    monkeypatch.setattr(config, "INDUSTRY_CLASSIFIER_ENABLED", True)

    assert not industry_classifier.is_available()


@pytest.mark.parametrize(
    "overrides",
    [
        {"format_version": 99},
        {"embedding_model": "another-model"},
        {"words_per_chunk": 999},
        {"max_chunks": 1},
    ],
)
def test_incompatible_model_is_not_used(tmp_path, monkeypatch, overrides):
    enable_fake_classifier(tmp_path, monkeypatch, **overrides)

    assert not industry_classifier.is_available()


def test_model_needs_embedding_model(fake_classifier, monkeypatch):
    # Chỉ còn cách tính dự phòng thì vector không giống lúc huấn luyện.
    monkeypatch.setattr(
        embedding,
        "get_model_name",
        lambda: embedding.FALLBACK_MODEL_NAME,
    )
    industry_classifier.reset_classifier_cache()

    assert not industry_classifier.is_available()


def test_embedding_failure_returns_none(fake_classifier, monkeypatch):
    monkeypatch.setattr(embedding, "encode_texts", lambda texts: [])

    assert industry_classifier.classify_text(fake_cv_text("FOOD-AND-BEVERAGES")) is None


# ---- API ----

def test_upload_creates_classification(client, fake_classifier):
    headers = create_candidate(client, "ungvien@example.com")
    cv_id = upload_cv(client, headers).json()["id"]

    response = client.get("/candidate/cv/classification", headers=headers)

    assert response.status_code == 200, response.text

    body = response.json()
    assert body["cv_id"] == cv_id
    assert body["label"] == "INFORMATION-TECHNOLOGY"
    assert body["label_name"] == "Công nghệ thông tin"
    assert 0.0 < body["confidence"] <= 1.0
    assert len(body["top_labels"]) == 3
    assert body["top_labels"][0]["label_name"] == "Công nghệ thông tin"
    assert body["model_name"] == "embedding-logreg-v1"
    assert body["min_confidence"] == config.INDUSTRY_FILTER_MIN_CONFIDENCE
    assert body["is_confident"] == (body["confidence"] >= body["min_confidence"])


@pytest.mark.parametrize("threshold, expected", [(0.0, True), (1.0, False)])
def test_is_confident_follows_filter_threshold(client, fake_classifier, monkeypatch, threshold, expected):
    monkeypatch.setattr(config, "INDUSTRY_FILTER_MIN_CONFIDENCE", threshold)
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)

    body = client.get("/candidate/cv/classification", headers=headers).json()

    assert body["is_confident"] is expected
    assert body["min_confidence"] == threshold


def test_explanation_hides_uncertain_cv_industry(monkeypatch):
    from types import SimpleNamespace

    from app import explanation_service

    item = CVClassification(cv_id=1, label="AUTOMOBILE", confidence=0.15, top_labels=[])

    class FakeSession:
        def scalar(self, _query):
            return item

    monkeypatch.setattr(config, "INDUSTRY_FILTER_MIN_CONFIDENCE", 0.5)
    assert explanation_service.get_cv_industry(SimpleNamespace(id=1), FakeSession()) is None

    item.confidence = 0.8
    assert explanation_service.get_cv_industry(SimpleNamespace(id=1), FakeSession()) == "Ô tô"


def test_new_upload_replaces_classification(
    client,
    session_factory,
    fake_classifier,
):
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)
    upload_cv(client, headers, text=fake_cv_text("FOOD-AND-BEVERAGES", seed=7))

    response = client.get("/candidate/cv/classification", headers=headers)

    assert response.json()["label"] == "FOOD-AND-BEVERAGES"
    assert count_classifications(session_factory) == 1


def test_delete_cv_removes_classification(
    client,
    session_factory,
    fake_classifier,
):
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)
    assert count_classifications(session_factory) == 1

    response = client.delete("/candidate/cv", headers=headers)

    assert response.status_code == 204
    assert count_classifications(session_factory) == 0


def test_rerun_classification_keeps_one_record(
    client,
    session_factory,
    fake_classifier,
):
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)

    response = client.post("/candidate/cv/classification", headers=headers)

    assert response.status_code == 200, response.text
    assert response.json()["label"] == "INFORMATION-TECHNOLOGY"
    assert count_classifications(session_factory) == 1


def test_rerun_extraction_keeps_classification(client, fake_classifier):
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)

    client.post("/candidate/cv/extraction", headers=headers)
    response = client.get("/candidate/cv/classification", headers=headers)

    assert response.status_code == 200


# Không có mô hình thì vẫn tải CV lên được, chỉ là chưa có nhóm ngành.
def test_upload_without_model(client, session_factory):
    headers = create_candidate(client, "ungvien@example.com")

    upload_response = upload_cv(client, headers)
    get_response = client.get("/candidate/cv/classification", headers=headers)
    post_response = client.post("/candidate/cv/classification", headers=headers)

    assert upload_response.status_code == 201
    assert get_response.status_code == 404
    assert post_response.status_code == 503
    assert count_classifications(session_factory) == 0


# Lỗi bất ngờ khi phân loại không được làm hỏng việc tải CV lên.
def test_upload_survives_classifier_error(
    client,
    session_factory,
    fake_classifier,
    monkeypatch,
):
    def broken(text):
        raise RuntimeError("model crashed")

    monkeypatch.setattr(industry_classifier, "classify_text", broken)
    headers = create_candidate(client, "ungvien@example.com")

    response = upload_cv(client, headers)

    assert response.status_code == 201
    assert client.get("/candidate/cv", headers=headers).status_code == 200
    assert count_classifications(session_factory) == 0


def test_cv_without_text_is_not_classified(client, fake_classifier):
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers, content=build_pdf_without_text_bytes())

    get_response = client.get("/candidate/cv/classification", headers=headers)
    post_response = client.post("/candidate/cv/classification", headers=headers)

    assert get_response.status_code == 404
    assert post_response.status_code == 422


def test_classification_without_cv(client, fake_classifier):
    headers = create_candidate(client, "ungvien@example.com")

    assert client.get(
        "/candidate/cv/classification",
        headers=headers,
    ).status_code == 404
    assert client.post(
        "/candidate/cv/classification",
        headers=headers,
    ).status_code == 404


def test_classification_without_profile(client):
    headers = register_and_login(client, "ungvien@example.com", "candidate")

    response = client.get("/candidate/cv/classification", headers=headers)

    assert response.status_code == 409


def test_classification_requires_candidate(client):
    employer_headers = create_employer(client, "ntd@example.com")

    assert client.get(
        "/candidate/cv/classification",
        headers=employer_headers,
    ).status_code == 403
    assert client.get("/candidate/cv/classification").status_code == 401


def test_candidate_only_sees_own_classification(client, fake_classifier):
    first = create_candidate(client, "a@example.com")
    second = create_candidate(client, "b@example.com")
    upload_cv(client, first, text=fake_cv_text("FOOD-AND-BEVERAGES", seed=3))
    upload_cv(client, second, text=fake_cv_text("ACCOUNTANT", seed=4))

    first_label = client.get(
        "/candidate/cv/classification",
        headers=first,
    ).json()["label"]
    second_label = client.get(
        "/candidate/cv/classification",
        headers=second,
    ).json()["label"]

    assert first_label == "FOOD-AND-BEVERAGES"
    assert second_label == "ACCOUNTANT"
