"""Kiểm thử phần lưu sẵn vector của tin tuyển dụng (app/job_embeddings.py).

Không tải Sentence Transformers: hàm sinh vector được thay bằng hàm băm từ
trong tests/industry_fakes.py. Mặc định kiểm thử không có mô hình embedding,
khi đó phần chấm điểm phải quay về cách tính cũ.
"""

import numpy as np
import pytest
from sqlalchemy import func, select

from app import embedding, industry_features, job_embeddings, matching
from app.models import JobEmbedding, JobMatch
from tests.helpers import build_pdf_bytes, create_candidate, create_employer, create_job
from tests.industry_fakes import FAKE_MODEL_NAME, fake_cv_text, fake_vector, install_fake_encoder


IT = "INFORMATION-TECHNOLOGY"
EXPECTED_MODEL_NAME = f"{FAKE_MODEL_NAME}#chunks-80x8"


# Bộ sinh vector giả có đếm số đoạn văn bản đã sinh vector.
@pytest.fixture()
def fake_encoder(monkeypatch):
    install_fake_encoder(monkeypatch)
    calls = {"texts": 0}

    def encode(texts):
        calls["texts"] += len(texts)
        return [fake_vector(text) for text in texts]

    monkeypatch.setattr(embedding, "encode_texts", encode)

    return calls


def count_embeddings(session_factory) -> int:
    with session_factory() as database_session:
        return database_session.scalar(select(func.count()).select_from(JobEmbedding))


def create_jobs(client, count: int = 3) -> list[int]:
    headers = create_employer(client, "ntd@example.com")

    return [
        create_job(
            client,
            headers,
            title=f"Lap trinh vien {index}",
            description=fake_cv_text(IT, words=40, seed=index),
            requirements="python java api",
        )
        for index in range(count)
    ]


def upload_cv(client, email: str = "uv@example.com"):
    headers = create_candidate(client, email)
    response = client.post(
        "/candidate/cv",
        files={"file": ("cv.pdf", build_pdf_bytes(fake_cv_text(IT, words=48, seed=100)), "application/pdf")},
        headers=headers,
    )

    assert response.status_code == 201, response.text

    return headers


def load_jobs(session_factory):
    from app.models import Job

    database_session = session_factory()

    return database_session, list(database_session.scalars(select(Job).order_by(Job.id)))


# ---- Không có mô hình embedding ----


def test_unavailable_without_embedding_model(session_factory, client):
    create_jobs(client, 1)
    database_session, jobs = load_jobs(session_factory)

    with database_session:
        assert job_embeddings.current_model_name() is None
        assert job_embeddings.is_available() is False
        assert job_embeddings.get_job_vectors(jobs, database_session) is None
        assert job_embeddings.similarity_scores("cv", jobs, database_session) is None


def test_without_model_matching_uses_old_method(client, session_factory):
    create_jobs(client, 2)
    upload_cv(client)

    with session_factory() as database_session:
        names = set(database_session.scalars(select(JobMatch.model_name)))

    assert names == {embedding.FALLBACK_MODEL_NAME}
    assert count_embeddings(session_factory) == 0


# ---- Có mô hình embedding ----


def test_model_name_includes_chunking(fake_encoder):
    assert job_embeddings.current_model_name() == EXPECTED_MODEL_NAME


def test_vectors_are_saved_once_and_reused(client, session_factory, fake_encoder):
    create_jobs(client, 3)
    database_session, jobs = load_jobs(session_factory)

    with database_session:
        first = job_embeddings.get_job_vectors(jobs, database_session)
        database_session.commit()
        used = fake_encoder["texts"]

        second = job_embeddings.get_job_vectors(jobs, database_session)

        assert used > 0
        assert fake_encoder["texts"] == used
        assert set(first) == {job.id for job in jobs}
        assert all(np.allclose(first[job.id], second[job.id]) for job in jobs)

    assert count_embeddings(session_factory) == 3


def test_saved_vector_matches_chunked_embedding(client, session_factory, fake_encoder):
    create_jobs(client, 1)
    database_session, jobs = load_jobs(session_factory)

    with database_session:
        vectors = job_embeddings.get_job_vectors(jobs, database_session)
        expected = industry_features.embed_documents([job_embeddings.job_text(jobs[0])])[0]

    assert vectors[jobs[0].id].dtype == np.float32
    assert np.allclose(vectors[jobs[0].id], expected, atol=1e-6)


def test_vectors_from_another_model_are_recomputed(client, session_factory, fake_encoder):
    create_jobs(client, 2)
    database_session, jobs = load_jobs(session_factory)

    with database_session:
        job_embeddings.get_job_vectors(jobs, database_session)

        for item in database_session.scalars(select(JobEmbedding)):
            item.model_name = "mo-hinh-cu#chunks-80x8"

        database_session.commit()
        before = fake_encoder["texts"]

        job_embeddings.get_job_vectors(jobs, database_session)
        database_session.commit()

        assert fake_encoder["texts"] > before
        names = set(database_session.scalars(select(JobEmbedding.model_name)))

    assert names == {EXPECTED_MODEL_NAME}


def test_many_jobs_are_embedded_in_batches(client, session_factory, fake_encoder, monkeypatch):
    monkeypatch.setattr(job_embeddings, "EMBEDDING_BATCH_SIZE", 2)
    calls = []
    original = industry_features.embed_documents

    def counting(texts):
        calls.append(len(texts))
        return original(texts)

    monkeypatch.setattr(industry_features, "embed_documents", counting)
    create_jobs(client, 5)
    database_session, jobs = load_jobs(session_factory)

    with database_session:
        vectors = job_embeddings.get_job_vectors(jobs, database_session)

    assert calls == [2, 2, 1]
    assert len(vectors) == 5


def test_similarity_scores_are_cosine_of_saved_vectors(client, session_factory, fake_encoder):
    create_jobs(client, 3)
    database_session, jobs = load_jobs(session_factory)
    cv_text = fake_cv_text(IT, words=48, seed=100)

    with database_session:
        scores = job_embeddings.similarity_scores(cv_text, jobs, database_session)
        vectors = job_embeddings.get_job_vectors(jobs, database_session)

    cv_vector = np.asarray(industry_features.embed_documents([cv_text])[0])
    expected = [float(np.clip(vectors[job.id] @ cv_vector, 0, 1)) for job in jobs]

    assert scores == pytest.approx(expected, abs=1e-5)
    assert all(0.0 <= score <= 1.0 for score in scores)


def test_empty_source_text_gives_zero(client, session_factory, fake_encoder):
    create_jobs(client, 2)
    database_session, jobs = load_jobs(session_factory)

    with database_session:
        assert job_embeddings.similarity_scores("  ", jobs, database_session) == [0.0, 0.0]
        assert job_embeddings.similarity_scores("cv", [], database_session) == []


def test_embedding_failure_returns_none(client, session_factory, fake_encoder, monkeypatch):
    create_jobs(client, 1)
    monkeypatch.setattr(industry_features, "embed_documents", lambda texts: None)
    database_session, jobs = load_jobs(session_factory)

    with database_session:
        assert job_embeddings.similarity_scores("cv", jobs, database_session) is None


# ---- Qua API ----


def test_uploading_cv_uses_saved_vectors(client, session_factory, fake_encoder):
    job_ids = create_jobs(client, 3)
    upload_cv(client)

    with session_factory() as database_session:
        matches = list(database_session.scalars(select(JobMatch)))

    assert {match.job_id for match in matches} == set(job_ids)
    assert {match.model_name for match in matches} == {EXPECTED_MODEL_NAME}
    assert all(match.semantic_score > 0 for match in matches)
    assert count_embeddings(session_factory) == 3


def test_second_cv_does_not_embed_jobs_again(client, session_factory, fake_encoder):
    create_jobs(client, 3)
    upload_cv(client, "uv1@example.com")
    after_first = fake_encoder["texts"]
    upload_cv(client, "uv2@example.com")
    used_by_second = fake_encoder["texts"] - after_first

    # Lần hai chỉ sinh vector cho CV (vài đoạn), không sinh lại cho 3 tin.
    cv_chunks = len(industry_features.split_into_chunks(fake_cv_text(IT, words=48, seed=100)))

    assert used_by_second <= cv_chunks * 2
    assert count_embeddings(session_factory) == 3


def test_editing_job_deletes_its_vector(client, session_factory, fake_encoder):
    headers = create_employer(client, "ntd@example.com")
    job_id = create_job(client, headers, description=fake_cv_text(IT, words=40, seed=1))
    upload_cv(client)

    assert count_embeddings(session_factory) == 1

    response = client.put(
        f"/employer/jobs/{job_id}",
        json={
            "title": "Tieu de moi",
            "description": "Mo ta moi hoan toan khac",
            "requirements": "Yeu cau moi",
            "location": None,
            "employment_type": None,
            "is_active": True,
        },
        headers=headers,
    )

    assert response.status_code == 200, response.text
    assert count_embeddings(session_factory) == 0


def test_single_job_match_uses_same_scores_as_list(client, session_factory, fake_encoder):
    job_ids = create_jobs(client, 2)
    headers = upload_cv(client)

    with session_factory() as database_session:
        saved = database_session.scalar(select(JobMatch).where(JobMatch.job_id == job_ids[0]))
        saved_score = saved.semantic_score

    response = client.post(f"/candidate/jobs/{job_ids[0]}/match", headers=headers)

    assert response.status_code == 200, response.text
    assert response.json()["semantic_score"] == saved_score


# ---- app/matching.py nhận điểm tính sẵn ----


def test_matching_uses_given_semantic_values():
    jobs = [{"title": "A", "description": "python", "requirements": "python"}]

    result = matching.match_cv_with_jobs(
        "cv", ["python"], jobs, semantic_values=[0.5], model_name="mo-hinh-x"
    )[0]

    assert result["semantic_score"] == 50.0
    assert result["model_name"] == "mo-hinh-x"


def test_matching_rejects_wrong_number_of_semantic_values():
    jobs = [{"title": "A", "description": "b", "requirements": "c"}]

    with pytest.raises(ValueError):
        matching.match_cv_with_jobs("cv", [], jobs, semantic_values=[0.1, 0.2])


# ---- Script build_job_embeddings.py ----


def test_build_script_embeds_open_jobs(client, session_factory, fake_encoder, capsys):
    import build_job_embeddings

    create_jobs(client, 2)

    assert build_job_embeddings.main(session_factory) == 0
    assert count_embeddings(session_factory) == 2
    assert "Tin đang tuyển: 2" in capsys.readouterr().out


def test_build_script_stops_without_model(session_factory, capsys):
    import build_job_embeddings

    assert build_job_embeddings.main(session_factory) == 1
    assert "Không dùng được mô hình" in capsys.readouterr().out
