"""Kiểm tra dữ liệu của tài khoản này không lọt sang tài khoản khác."""

from tests.helpers import (
    apply_to_job,
    create_candidate,
    create_employer,
    create_employer_with_job,
    create_job,
    pause_job,
    register_and_login,
)


def test_roles_cannot_use_each_other_endpoints(client):
    candidate_headers = register_and_login(client, "a@example.com", "candidate")
    employer_headers = register_and_login(client, "hr@example.com", "employer")

    # Nhà tuyển dụng không dùng được API của ứng viên.
    assert client.get(
        "/candidate/profile", headers=employer_headers
    ).status_code == 403
    assert client.get(
        "/candidate/applications", headers=employer_headers
    ).status_code == 403

    # Ứng viên không dùng được API của nhà tuyển dụng.
    assert client.get(
        "/employer/profile", headers=candidate_headers
    ).status_code == 403
    assert client.get(
        "/employer/jobs", headers=candidate_headers
    ).status_code == 403


def test_employer_cannot_read_or_edit_another_company_job(client):
    owner_headers, job_id = create_employer_with_job(
        client,
        "owner@example.com",
        "Alpha Corp",
    )
    other_headers = create_employer(client, "other@example.com", "Beta Corp")

    # Tin của doanh nghiệp khác không xuất hiện trong danh sách của mình.
    assert client.get("/employer/jobs", headers=other_headers).json() == []

    assert client.get(
        f"/employer/jobs/{job_id}", headers=other_headers
    ).status_code == 404

    update_response = client.put(
        f"/employer/jobs/{job_id}",
        json={
            "title": "Bi sua trom",
            "description": "Mo ta",
            "requirements": "Yeu cau",
            "location": "Hà Nội",
            "employment_type": "Toàn thời gian",
            "is_active": True,
        },
        headers=other_headers,
    )
    assert update_response.status_code == 404

    # Tin gốc không bị thay đổi.
    original = client.get(
        f"/employer/jobs/{job_id}", headers=owner_headers
    ).json()
    assert original["title"] == "Business Analyst"


def test_employer_cannot_read_applicants_of_another_company(client):
    owner_headers, job_id = create_employer_with_job(
        client,
        "owner@example.com",
        "Alpha Corp",
    )
    candidate_headers = create_candidate(client, "thao@example.com")
    apply_to_job(client, candidate_headers, job_id)

    other_headers = create_employer(client, "other@example.com", "Beta Corp")

    assert client.get(
        f"/employer/jobs/{job_id}/applications", headers=other_headers
    ).status_code == 404

    assert len(
        client.get(
            f"/employer/jobs/{job_id}/applications", headers=owner_headers
        ).json()
    ) == 1


def test_candidate_only_sees_own_applications(client):
    _, job_id = create_employer_with_job(client, "hr@example.com")

    first_headers = create_candidate(client, "a@example.com", "Ung vien A")
    second_headers = create_candidate(client, "b@example.com", "Ung vien B")

    apply_to_job(client, first_headers, job_id)
    apply_to_job(client, second_headers, job_id)

    first_view = client.get(
        "/candidate/applications", headers=first_headers
    ).json()
    assert len(first_view) == 1

    second_view = client.get(
        "/candidate/applications", headers=second_headers
    ).json()
    assert len(second_view) == 1

    assert first_view[0]["id"] != second_view[0]["id"]


def test_candidate_cannot_cancel_an_application_of_someone_else(client):
    _, job_id = create_employer_with_job(client, "hr@example.com")

    first_headers = create_candidate(client, "a@example.com", "Ung vien A")
    second_headers = create_candidate(client, "b@example.com", "Ung vien B")
    apply_to_job(client, first_headers, job_id)

    # Ứng viên B chưa ứng tuyển nên không có gì để hủy ở công việc này.
    assert client.delete(
        f"/candidate/applications/{job_id}", headers=second_headers
    ).status_code == 404

    # Đơn của ứng viên A vẫn còn nguyên.
    assert len(
        client.get("/candidate/applications", headers=first_headers).json()
    ) == 1


def test_candidate_without_profile_cannot_apply(client):
    _, job_id = create_employer_with_job(client, "hr@example.com")
    headers = register_and_login(client, "a@example.com", "candidate")

    response = client.post(
        f"/candidate/applications/{job_id}", headers=headers
    )

    assert response.status_code == 409


def test_employer_without_profile_cannot_post_a_job(client):
    headers = register_and_login(client, "hr@example.com", "employer")

    response = client.post(
        "/employer/jobs",
        json={
            "title": "Business Analyst",
            "description": "Mo ta",
            "requirements": "Yeu cau",
            "location": "Hà Nội",
            "employment_type": "Toàn thời gian",
        },
        headers=headers,
    )

    assert response.status_code == 409


def test_cannot_apply_twice_or_to_a_paused_job(client):
    employer_headers, job_id = create_employer_with_job(
        client, "hr@example.com"
    )
    candidate_headers = create_candidate(client, "thao@example.com")

    apply_to_job(client, candidate_headers, job_id)

    duplicate = client.post(
        f"/candidate/applications/{job_id}", headers=candidate_headers
    )
    assert duplicate.status_code == 409

    paused_job_id = create_job(client, employer_headers, "Tin tam dung")
    pause_job(client, employer_headers, paused_job_id)

    response = client.post(
        f"/candidate/applications/{paused_job_id}", headers=candidate_headers
    )
    assert response.status_code == 404


def test_profile_returns_not_found_before_it_is_created(client):
    candidate_headers = register_and_login(client, "a@example.com", "candidate")
    employer_headers = register_and_login(client, "hr@example.com", "employer")

    assert client.get(
        "/candidate/profile", headers=candidate_headers
    ).status_code == 404
    assert client.get(
        "/employer/profile", headers=employer_headers
    ).status_code == 404
