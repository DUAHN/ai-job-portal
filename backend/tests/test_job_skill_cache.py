"""Kiểm thử phần lưu sẵn kỹ năng của tin tuyển dụng (app/job_skill_cache.py)."""

import pytest
from sqlalchemy import func, select

from app import job_skill_cache, job_skills, matching
from app.models import Job, JobSkillSet
from tests.helpers import build_pdf_bytes, create_candidate, create_employer, create_job


REQUIREMENTS = "Thành thạo Python, FastAPI. Biết SQL và Git."
DESCRIPTION = "Xây dựng API cho hệ thống nội bộ."


def count_rows(session_factory) -> int:
    with session_factory() as database_session:
        return database_session.scalar(select(func.count()).select_from(JobSkillSet))


def create_jobs(client, count: int = 3) -> list[int]:
    headers = create_employer(client, "ntd@example.com")

    return [
        create_job(
            client,
            headers,
            title=f"Lap trinh vien {index}",
            description=DESCRIPTION,
            requirements=REQUIREMENTS,
        )
        for index in range(count)
    ]


def load_jobs(session_factory):
    database_session = session_factory()

    return database_session, list(database_session.scalars(select(Job).order_by(Job.id)))


# Đếm số lần phải đọc kỹ năng từ văn bản.
@pytest.fixture()
def extract_calls(monkeypatch):
    calls = {"count": 0}
    original = job_skills.extract_job_skills

    def counting(*args, **kwargs):
        calls["count"] += 1
        return original(*args, **kwargs)

    monkeypatch.setattr(job_skill_cache, "extract_job_skills", counting)

    return calls


def test_skills_are_saved_and_equal_fresh_extraction(client, session_factory):
    create_jobs(client, 2)
    database_session, jobs = load_jobs(session_factory)

    with database_session:
        result = job_skill_cache.get_skills_for_jobs(jobs, database_session)
        database_session.commit()

    expected = job_skills.extract_job_skills(REQUIREMENTS, DESCRIPTION)

    assert expected
    assert result == [expected, expected]
    assert count_rows(session_factory) == 2


def test_saved_skills_are_reused(client, session_factory, extract_calls):
    create_jobs(client, 3)
    database_session, jobs = load_jobs(session_factory)

    with database_session:
        job_skill_cache.get_skills_for_jobs(jobs, database_session)
        database_session.commit()
        assert extract_calls["count"] == 3

        job_skill_cache.get_skills_for_jobs(jobs, database_session)

        assert extract_calls["count"] == 3


def test_new_job_is_extracted_without_redoing_old_ones(client, session_factory, extract_calls):
    create_jobs(client, 2)
    database_session, jobs = load_jobs(session_factory)

    with database_session:
        job_skill_cache.get_skills_for_jobs(jobs, database_session)
        database_session.commit()

    employer = create_employer(client, "ntd2@example.com")
    create_job(client, employer, description=DESCRIPTION, requirements=REQUIREMENTS)
    extract_calls["count"] = 0
    database_session, jobs = load_jobs(session_factory)

    with database_session:
        job_skill_cache.get_skills_for_jobs(jobs, database_session)

    assert extract_calls["count"] == 1


def test_changed_dictionary_version_recomputes(client, session_factory, extract_calls, monkeypatch):
    create_jobs(client, 2)
    database_session, jobs = load_jobs(session_factory)

    with database_session:
        job_skill_cache.get_skills_for_jobs(jobs, database_session)
        database_session.commit()
        monkeypatch.setattr(job_skill_cache, "DICTIONARY_VERSION", "other-version")
        extract_calls["count"] = 0

        job_skill_cache.get_skills_for_jobs(jobs, database_session)
        database_session.commit()

        assert extract_calls["count"] == 2

    assert count_rows(session_factory) == 2


def test_dictionary_version_follows_dictionary_content(monkeypatch):
    before = job_skill_cache._build_dictionary_version()
    monkeypatch.setitem(job_skill_cache.SKILL_ALIASES, "Ky nang moi", ("ky nang moi",))

    assert job_skill_cache._build_dictionary_version() != before


def test_job_without_skills_is_saved_as_empty_list(client, session_factory, extract_calls):
    headers = create_employer(client, "ntd@example.com")
    create_job(client, headers, description="Mo ta", requirements="Cham chi")
    database_session, jobs = load_jobs(session_factory)

    with database_session:
        assert job_skill_cache.get_skills_for_jobs(jobs, database_session) == [[]]
        database_session.commit()
        job_skill_cache.get_skills_for_jobs(jobs, database_session)

    # Danh sách rỗng cũng là kết quả đã biết, không đọc lại.
    assert extract_calls["count"] == 1


def test_empty_job_list():
    assert job_skill_cache.get_skills_for_jobs([], None) == []


def test_editing_job_clears_saved_skills(client, session_factory):
    employer = create_employer(client, "ntd@example.com")
    job_id = create_job(
        client,
        employer,
        description=DESCRIPTION,
        requirements=REQUIREMENTS,
    )
    candidate = create_candidate(client, "uv@example.com")
    response = client.post(
        "/candidate/cv",
        files={"file": ("cv.pdf", build_pdf_bytes("Lap trinh vien Python"), "application/pdf")},
        headers=candidate,
    )
    assert response.status_code == 201, response.text
    assert count_rows(session_factory) == 1

    response = client.put(
        f"/employer/jobs/{job_id}",
        json={
            "title": "Lap trinh vien Java",
            "description": "Phat trien he thong",
            "requirements": "Thanh thao Java, Spring Boot",
            "location": None,
            "employment_type": None,
            "is_active": True,
        },
        headers=employer,
    )

    assert response.status_code == 200, response.text
    assert count_rows(session_factory) == 0


def test_matching_scores_use_saved_skills(client, session_factory):
    create_jobs(client, 1)
    candidate = create_candidate(client, "uv@example.com")
    response = client.post(
        "/candidate/cv",
        files={
            "file": (
                "cv.pdf",
                build_pdf_bytes("KY NANG\nPython, FastAPI, SQL, Git\nLap trinh vien backend"),
                "application/pdf",
            )
        },
        headers=candidate,
    )
    assert response.status_code == 201, response.text

    body = client.get("/candidate/job-recommendations", headers=candidate).json()

    assert count_rows(session_factory) == 1
    assert body["items"][0]["skill_score"] > 0
    assert body["items"][0]["matched_skills"]


def test_match_uses_given_job_skill_lists_without_reading_text(monkeypatch):
    def fail(*_args, **_kwargs):
        raise AssertionError("Không được đọc kỹ năng từ văn bản khi đã có sẵn")

    monkeypatch.setattr(matching, "extract_job_skills", fail)

    results = matching.match_cv_with_jobs(
        "cv python",
        ["Python"],
        [{"title": "t", "description": "d", "requirements": "r"}],
        job_skill_lists=[["Python", "SQL"]],
    )

    assert results[0]["skill_score"] == 50.0
    assert results[0]["matched_skills"] == ["Python"]
    assert results[0]["missing_skills"] == ["SQL"]


def test_match_rejects_wrong_number_of_skill_lists():
    with pytest.raises(ValueError):
        matching.match_cv_with_jobs(
            "cv",
            [],
            [{"title": "t", "description": "d", "requirements": "r"}],
            job_skill_lists=[],
        )
