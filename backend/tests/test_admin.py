from tests.helpers import (
    create_admin,
    create_candidate_and_apply,
    create_employer,
    create_employer_with_job,
    create_job,
    register_and_login,
    set_user_active,
)


def test_public_registration_cannot_create_admin(client):

    response = client.post(
        "/auth/register",
        json={
            "email": "hacker@example.com",
            "password": "Password123!",
            "role": "admin",
        },
    )

    assert response.status_code == 422


def test_candidate_and_employer_are_blocked_from_admin_routes(client):

    candidate_headers = register_and_login(
        client,
        "cand@example.com",
        "candidate",
    )
    employer_headers = register_and_login(
        client,
        "emp@example.com",
        "employer",
    )

    for headers in (candidate_headers, employer_headers):
        assert client.get("/admin/overview", headers=headers).status_code == 403
        assert client.get("/admin/users", headers=headers).status_code == 403
        assert client.get("/admin/jobs", headers=headers).status_code == 403

    # Chưa đăng nhập thì bị chặn ở tầng xác thực với mã 401, không phải 403.
    assert client.get("/admin/users").status_code == 401


def test_overview_counts_users_jobs_and_applications(client, session_factory):

    admin_headers = create_admin(client, session_factory, "admin@example.com")
    _, job_id = create_employer_with_job(
        client,
        "hr@example.com",
        "Acme Co",
    )

    candidate_headers = register_and_login(
        client,
        "thao@example.com",
        "candidate",
    )
    client.put(
        "/candidate/profile",
        json={
            "full_name": "Thao",
            "phone": None,
            "location": None,
            "bio": None,
        },
        headers=candidate_headers,
    )
    client.post(
        f"/candidate/applications/{job_id}",
        headers=candidate_headers,
    )

    overview = client.get("/admin/overview", headers=admin_headers).json()

    assert overview["candidate_count"] == 1
    assert overview["employer_count"] == 1
    assert overview["admin_count"] == 1
    assert overview["active_job_count"] == 1
    assert overview["paused_job_count"] == 0
    assert overview["application_count"] == 1
    assert overview["locked_user_count"] == 0


def test_admin_locks_account_and_login_is_refused(client, session_factory):

    admin_headers = create_admin(client, session_factory, "admin@example.com")
    register_and_login(client, "victim@example.com", "candidate")

    users = client.get("/admin/users", headers=admin_headers).json()
    victim = next(
        user for user in users if user["email"] == "victim@example.com"
    )

    lock_response = client.put(
        f"/admin/users/{victim['id']}/status",
        json={"is_active": False},
        headers=admin_headers,
    )
    assert lock_response.status_code == 200
    assert lock_response.json()["is_active"] is False

    refused_login = client.post(
        "/auth/login",
        json={"email": "victim@example.com", "password": "Password123!"},
    )
    assert refused_login.status_code == 403

    unlock_response = client.put(
        f"/admin/users/{victim['id']}/status",
        json={"is_active": True},
        headers=admin_headers,
    )
    assert unlock_response.json()["is_active"] is True

    allowed_login = client.post(
        "/auth/login",
        json={"email": "victim@example.com", "password": "Password123!"},
    )
    assert allowed_login.status_code == 200


def test_admin_cannot_lock_own_account(client, session_factory):

    admin_headers = create_admin(client, session_factory, "admin@example.com")
    me = client.get("/auth/me", headers=admin_headers).json()

    response = client.put(
        f"/admin/users/{me['id']}/status",
        json={"is_active": False},
        headers=admin_headers,
    )

    assert response.status_code == 409


def test_admin_sees_all_jobs_and_can_hide_one(client, session_factory):

    admin_headers = create_admin(client, session_factory, "admin@example.com")
    _, job_id = create_employer_with_job(client, "hr@example.com", "Acme Co")

    jobs = client.get("/admin/jobs", headers=admin_headers).json()
    assert len(jobs) == 1
    assert jobs[0]["company_name"] == "Acme Co"
    assert jobs[0]["application_count"] == 0

    hide_response = client.put(
        f"/admin/jobs/{job_id}/status",
        json={"is_active": False},
        headers=admin_headers,
    )
    assert hide_response.status_code == 200
    assert hide_response.json()["is_active"] is False

    # Tin bị ẩn không còn hiển thị công khai nhưng admin vẫn thấy.
    assert client.get("/jobs").json()["total"] == 0
    assert len(client.get("/admin/jobs", headers=admin_headers).json()) == 1

    client.put(
        f"/admin/jobs/{job_id}/status",
        json={"is_active": True},
        headers=admin_headers,
    )
    assert client.get("/jobs").json()["total"] == 1


def test_missing_user_and_job_return_not_found(client, session_factory):

    admin_headers = create_admin(client, session_factory, "admin@example.com")

    assert (
        client.put(
            "/admin/users/9999/status",
            json={"is_active": False},
            headers=admin_headers,
        ).status_code
        == 404
    )
    assert (
        client.put(
            "/admin/jobs/9999/status",
            json={"is_active": False},
            headers=admin_headers,
        ).status_code
        == 404
    )


def test_locked_candidate_disappears_from_employer_applicant_list(client, session_factory):

    admin_headers = create_admin(client, session_factory, "admin@example.com")
    employer_headers = register_and_login(client, "hr@example.com", "employer")
    client.put(
        "/employer/profile",
        json={
            "company_name": "Acme Co",
            "website": None,
            "location": None,
            "description": None,
        },
        headers=employer_headers,
    )
    job_id = client.post(
        "/employer/jobs",
        json={
            "title": "Business Analyst",
            "description": "Mo ta",
            "requirements": "Yeu cau",
            "location": "Hà Nội",
            "employment_type": "Toàn thời gian",
        },
        headers=employer_headers,
    ).json()["id"]

    create_candidate_and_apply(client, "a@example.com", job_id)
    create_candidate_and_apply(client, "b@example.com", job_id)

    applicants = client.get(
        f"/employer/jobs/{job_id}/applications",
        headers=employer_headers,
    ).json()
    assert len(applicants) == 2

    set_user_active(client, admin_headers, "a@example.com", False)

    applicants = client.get(
        f"/employer/jobs/{job_id}/applications",
        headers=employer_headers,
    ).json()
    assert len(applicants) == 1
    assert applicants[0]["email"] == "b@example.com"

    # Mở khóa thì đơn cũ hiện lại, không bị mất.
    set_user_active(client, admin_headers, "a@example.com", True)

    applicants = client.get(
        f"/employer/jobs/{job_id}/applications",
        headers=employer_headers,
    ).json()
    assert len(applicants) == 2


def test_locked_employer_jobs_disappear_from_public_pages(client, session_factory):

    admin_headers = create_admin(client, session_factory, "admin@example.com")
    _, job_id = create_employer_with_job(client, "hr@example.com", "Acme Co")

    assert client.get("/jobs").json()["total"] == 1
    assert client.get(f"/jobs/{job_id}").status_code == 200
    assert client.get("/jobs/filters").json()["locations"] == ["Hà Nội"]

    set_user_active(client, admin_headers, "hr@example.com", False)

    assert client.get("/jobs").json()["total"] == 0
    assert client.get(f"/jobs/{job_id}").status_code == 404
    assert client.get("/jobs/filters").json()["locations"] == []

    set_user_active(client, admin_headers, "hr@example.com", True)

    assert client.get("/jobs").json()["total"] == 1
    assert client.get(f"/jobs/{job_id}").status_code == 200


def test_candidate_sees_unavailable_when_employer_is_locked(client, session_factory):

    admin_headers = create_admin(client, session_factory, "admin@example.com")
    _, job_id = create_employer_with_job(client, "hr@example.com", "Acme Co")

    candidate_headers = register_and_login(
        client,
        "thao@example.com",
        "candidate",
    )
    client.put(
        "/candidate/profile",
        json={
            "full_name": "Thao",
            "phone": None,
            "location": None,
            "bio": None,
        },
        headers=candidate_headers,
    )
    client.post(
        f"/candidate/applications/{job_id}",
        headers=candidate_headers,
    )

    applications = client.get(
        "/candidate/applications",
        headers=candidate_headers,
    ).json()
    assert applications[0]["job_availability"] == "available"

    set_user_active(client, admin_headers, "hr@example.com", False)

    applications = client.get(
        "/candidate/applications",
        headers=candidate_headers,
    ).json()
    assert len(applications) == 1
    assert applications[0]["job_availability"] == "unavailable"

    set_user_active(client, admin_headers, "hr@example.com", True)

    applications = client.get(
        "/candidate/applications",
        headers=candidate_headers,
    ).json()
    assert applications[0]["job_availability"] == "available"


def test_paused_job_reports_paused_not_unavailable(client, session_factory):

    create_admin(client, session_factory, "admin@example.com")
    employer_headers = register_and_login(client, "hr@example.com", "employer")
    client.put(
        "/employer/profile",
        json={
            "company_name": "Acme Co",
            "website": None,
            "location": None,
            "description": None,
        },
        headers=employer_headers,
    )
    job_id = client.post(
        "/employer/jobs",
        json={
            "title": "Business Analyst",
            "description": "Mo ta",
            "requirements": "Yeu cau",
            "location": "Hà Nội",
            "employment_type": "Toàn thời gian",
        },
        headers=employer_headers,
    ).json()["id"]

    candidate_headers = register_and_login(
        client,
        "thao@example.com",
        "candidate",
    )
    client.put(
        "/candidate/profile",
        json={
            "full_name": "Thao",
            "phone": None,
            "location": None,
            "bio": None,
        },
        headers=candidate_headers,
    )
    client.post(
        f"/candidate/applications/{job_id}",
        headers=candidate_headers,
    )

    client.put(
        f"/employer/jobs/{job_id}",
        json={
            "title": "Business Analyst",
            "description": "Mo ta",
            "requirements": "Yeu cau",
            "location": "Hà Nội",
            "employment_type": "Toàn thời gian",
            "is_active": False,
        },
        headers=employer_headers,
    )

    applications = client.get(
        "/candidate/applications",
        headers=candidate_headers,
    ).json()
    assert applications[0]["job_availability"] == "paused"


def test_cannot_apply_to_job_of_locked_employer(client, session_factory):

    admin_headers = create_admin(client, session_factory, "admin@example.com")
    _, job_id = create_employer_with_job(client, "hr@example.com", "Acme Co")

    set_user_active(client, admin_headers, "hr@example.com", False)

    candidate_headers = register_and_login(
        client,
        "thao@example.com",
        "candidate",
    )
    client.put(
        "/candidate/profile",
        json={
            "full_name": "Thao",
            "phone": None,
            "location": None,
            "bio": None,
        },
        headers=candidate_headers,
    )

    response = client.post(
        f"/candidate/applications/{job_id}",
        headers=candidate_headers,
    )

    assert response.status_code == 404
