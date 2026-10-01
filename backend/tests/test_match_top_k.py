"""Kiểm thử chấm hai bước (app/match_service.py).

Bước 1 so vector của CV với mọi tin đang tuyển, bước 2 chỉ chấm đầy đủ và lưu
config.MATCH_TOP_K tin giống nhất. Dùng bộ sinh vector giả trong
tests/industry_fakes.py; không có mô hình embedding thì hệ thống chấm tối đa
MAX_JOBS_WITHOUT_EMBEDDING tin mới nhất như trước.
"""

import pytest
from sqlalchemy import select

from app import config, match_service
from app.models import JobMatch
from tests.helpers import build_pdf_bytes, create_candidate, create_employer, create_job
from tests.industry_fakes import fake_cv_text, install_fake_encoder


IT = "INFORMATION-TECHNOLOGY"


@pytest.fixture()
def fake_model(monkeypatch):
    install_fake_encoder(monkeypatch)


# Tạo tin theo thứ tự trong danh sách, tin đầu tiên là tin cũ nhất.
def create_jobs(client, labels: list[str]) -> list[int]:
    headers = create_employer(client, "ntd@example.com")

    return [
        create_job(
            client,
            headers,
            title=f"Tin {index}",
            description=fake_cv_text(label, words=40, seed=index),
            requirements="Yeu cau ung vien",
        )
        for index, label in enumerate(labels)
    ]


def upload_it_cv(client):
    headers = create_candidate(client, "uv@example.com")
    response = client.post(
        "/candidate/cv",
        files={"file": ("cv.pdf", build_pdf_bytes(fake_cv_text(IT, words=48, seed=100)), "application/pdf")},
        headers=headers,
    )

    assert response.status_code == 201, response.text

    return headers


def scored_job_ids(session_factory) -> set[int]:
    with session_factory() as database_session:
        return set(database_session.scalars(select(JobMatch.job_id)))


def test_default_top_k():
    assert config.MATCH_TOP_K == 200


def test_get_open_jobs_returns_all_by_default(client, session_factory):
    job_ids = create_jobs(client, ["FOOD-AND-BEVERAGES"] * 4)

    with session_factory() as database_session:
        jobs = match_service.get_open_jobs(database_session)
        limited = match_service.get_open_jobs(database_session, limit=2)

    assert [job.id for job in jobs] == list(reversed(job_ids))
    assert len(limited) == 2


def test_only_top_k_jobs_are_scored(client, session_factory, fake_model, monkeypatch):
    monkeypatch.setattr(config, "MATCH_TOP_K", 2)
    job_ids = create_jobs(client, [IT, "FOOD-AND-BEVERAGES", IT, "FOOD-AND-BEVERAGES", "ACCOUNTANT"])

    upload_it_cv(client)

    # Hai tin CNTT giống CV nhất nên được chọn, dù không phải hai tin mới nhất.
    assert scored_job_ids(session_factory) == {job_ids[0], job_ids[2]}


def test_oldest_job_is_found_when_it_matches_best(client, session_factory, fake_model, monkeypatch):
    monkeypatch.setattr(config, "MATCH_TOP_K", 1)
    job_ids = create_jobs(client, [IT] + ["FOOD-AND-BEVERAGES"] * 5)

    upload_it_cv(client)

    assert scored_job_ids(session_factory) == {job_ids[0]}


def test_newest_job_cap_does_not_apply_with_embedding(client, session_factory, fake_model, monkeypatch):
    monkeypatch.setattr(match_service, "MAX_JOBS_WITHOUT_EMBEDDING", 2)
    job_ids = create_jobs(client, [IT, "FOOD-AND-BEVERAGES", "ACCOUNTANT", "FOOD-AND-BEVERAGES", IT])

    upload_it_cv(client)

    assert scored_job_ids(session_factory) == set(job_ids)


def test_without_embedding_newest_jobs_are_scored(client, session_factory, monkeypatch):
    monkeypatch.setattr(match_service, "MAX_JOBS_WITHOUT_EMBEDDING", 2)
    monkeypatch.setattr(config, "MATCH_TOP_K", 1)
    job_ids = create_jobs(client, [IT, "FOOD-AND-BEVERAGES", IT, "FOOD-AND-BEVERAGES"])

    upload_it_cv(client)

    # Không có mô hình thì MATCH_TOP_K không dùng tới, chấm 2 tin mới nhất.
    assert scored_job_ids(session_factory) == {job_ids[2], job_ids[3]}


def test_top_k_scores_equal_full_scoring(client, session_factory, fake_model, monkeypatch):
    create_jobs(client, [IT, "FOOD-AND-BEVERAGES", IT])
    upload_it_cv(client)

    with session_factory() as database_session:
        full = {
            match.job_id: (match.semantic_score, match.overall_score)
            for match in database_session.scalars(select(JobMatch))
        }

    monkeypatch.setattr(config, "MATCH_TOP_K", 1)

    with session_factory() as database_session:
        from app.models import CV

        cv = database_session.scalars(select(CV)).one()
        matches = match_service.run_matches_for_open_jobs(cv, database_session)
        top = [(match.job_id, match.semantic_score, match.overall_score) for match in matches]

    # Bước 1 chỉ chọn tin, điểm của tin được chọn giống hệt khi chấm toàn bộ.
    assert len(top) == 1
    job_id, semantic, overall = top[0]
    assert (semantic, overall) == full[job_id]
    assert semantic == max(score for score, _ in full.values())


def test_select_jobs_breaks_ties_by_newest(client, session_factory, fake_model, monkeypatch):
    monkeypatch.setattr(config, "MATCH_TOP_K", 2)
    create_jobs(client, ["FOOD-AND-BEVERAGES"] * 3)

    with session_factory() as database_session:
        from app.models import CV

        jobs = match_service.get_open_jobs(database_session)
        monkeypatch.setattr(match_service, "get_semantic_values", lambda *_args: [0.5, 0.5, 0.5])

        selected, values = match_service.select_jobs_to_score(CV(id=1), jobs, [], database_session)

    assert [job.id for job in selected] == [jobs[0].id, jobs[1].id]
    assert values == [0.5, 0.5]


def test_recommendations_list_scored_jobs(client, session_factory, fake_model, monkeypatch):
    monkeypatch.setattr(config, "MATCH_TOP_K", 3)
    create_jobs(client, [IT, "FOOD-AND-BEVERAGES", IT, "FOOD-AND-BEVERAGES", IT, "ACCOUNTANT"])
    headers = upload_it_cv(client)

    body = client.get("/candidate/job-recommendations", headers=headers).json()

    assert body["total"] == 3
    assert [item["overall_score"] for item in body["items"]] == sorted(
        (item["overall_score"] for item in body["items"]),
        reverse=True,
    )


def test_refresh_does_not_duplicate_matches(client, session_factory, fake_model, monkeypatch):
    monkeypatch.setattr(config, "MATCH_TOP_K", 2)
    create_jobs(client, [IT, "FOOD-AND-BEVERAGES", IT])
    headers = upload_it_cv(client)

    response = client.post("/candidate/job-recommendations", headers=headers)

    assert response.status_code == 200, response.text

    with session_factory() as database_session:
        count = len(list(database_session.scalars(select(JobMatch))))

    assert count == 2
