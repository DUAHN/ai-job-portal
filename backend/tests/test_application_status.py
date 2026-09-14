from tests.helpers import (
    create_candidate_and_apply,
    create_employer_with_job,
    register_and_login,
)


def test_new_application_starts_as_submitted(client):
    _, job_id = create_employer_with_job(
        client,
        "hr@alpha.example.com",
        "Alpha Co",
    )
    candidate_headers, application_id = create_candidate_and_apply(
        client,
        "a@example.com",
        job_id,
    )

    assert application_id > 0

    candidate_view = client.get(
        "/candidate/applications",
        headers=candidate_headers,
    ).json()
    assert candidate_view[0]["status"] == "submitted"


def test_employer_moves_application_through_statuses(client):
    employer_headers, job_id = create_employer_with_job(
        client,
        "hr@beta.example.com",
        "Beta Co",
    )
    candidate_headers, application_id = create_candidate_and_apply(
        client,
        "b@example.com",
        job_id,
    )

    for next_status in ["reviewing", "accepted", "rejected", "submitted"]:
        response = client.put(
            f"/employer/applications/{application_id}/status",
            json={"status": next_status},
            headers=employer_headers,
        )

        assert response.status_code == 200
        assert response.json()["status"] == next_status

        # Ứng viên phải thấy đúng trạng thái nhà tuyển dụng vừa đặt.
        candidate_view = client.get(
            "/candidate/applications",
            headers=candidate_headers,
        ).json()
        assert candidate_view[0]["status"] == next_status

        # Nhà tuyển dụng cũng thấy trạng thái mới trong danh sách ứng viên.
        employer_view = client.get(
            f"/employer/jobs/{job_id}/applications",
            headers=employer_headers,
        ).json()
        assert employer_view[0]["status"] == next_status


def test_employer_cannot_touch_another_company_application(client):
    _, job_id = create_employer_with_job(
        client,
        "hr@gamma.example.com",
        "Gamma Co",
    )
    _, application_id = create_candidate_and_apply(
        client,
        "c@example.com",
        job_id,
    )

    other_headers, _ = create_employer_with_job(
        client,
        "hr@delta.example.com",
        "Delta Co",
    )

    response = client.put(
        f"/employer/applications/{application_id}/status",
        json={"status": "accepted"},
        headers=other_headers,
    )

    assert response.status_code == 404


def test_candidate_cannot_change_status(client):
    _, job_id = create_employer_with_job(
        client,
        "hr@epsilon.example.com",
        "Epsilon Co",
    )
    candidate_headers, application_id = create_candidate_and_apply(
        client,
        "d@example.com",
        job_id,
    )

    response = client.put(
        f"/employer/applications/{application_id}/status",
        json={"status": "accepted"},
        headers=candidate_headers,
    )

    assert response.status_code == 403


def test_unknown_status_value_is_rejected(client):
    employer_headers, job_id = create_employer_with_job(
        client,
        "hr@zeta.example.com",
        "Zeta Co",
    )
    _, application_id = create_candidate_and_apply(
        client,
        "e@example.com",
        job_id,
    )

    response = client.put(
        f"/employer/applications/{application_id}/status",
        json={"status": "hired"},
        headers=employer_headers,
    )

    assert response.status_code == 422


def test_missing_application_returns_not_found(client):
    employer_headers, _ = create_employer_with_job(
        client,
        "hr@eta.example.com",
        "Eta Co",
    )

    response = client.put(
        "/employer/applications/9999/status",
        json={"status": "reviewing"},
        headers=employer_headers,
    )

    assert response.status_code == 404


def test_status_resets_when_candidate_reapplies(client):
    employer_headers, job_id = create_employer_with_job(
        client,
        "hr@theta.example.com",
        "Theta Co",
    )
    candidate_headers, application_id = create_candidate_and_apply(
        client,
        "f@example.com",
        job_id,
    )

    client.put(
        f"/employer/applications/{application_id}/status",
        json={"status": "rejected"},
        headers=employer_headers,
    )

    client.delete(
        f"/candidate/applications/{job_id}",
        headers=candidate_headers,
    )

    reapply_response = client.post(
        f"/candidate/applications/{job_id}",
        headers=candidate_headers,
    )

    assert reapply_response.status_code == 201
    assert reapply_response.json()["status"] == "submitted"
