from datetime import datetime, timedelta, timezone

import jwt

from app.config import ALGORITHM, SECRET_KEY
from tests.helpers import TEST_PASSWORD, register_and_login


def test_protected_route_requires_a_token(client):
    assert client.get("/auth/me").status_code == 401
    assert client.get("/candidate/profile").status_code == 401
    assert client.get("/employer/jobs").status_code == 401


def test_malformed_token_is_refused(client):
    for bad_token in ["", "abc", "a.b.c"]:
        response = client.get(
            "/auth/me",
            headers={"Authorization": f"Bearer {bad_token}"},
        )

        assert response.status_code == 401, bad_token


def test_token_signed_with_another_key_is_refused(client):
    headers = register_and_login(client, "a@example.com", "candidate")
    assert client.get("/auth/me", headers=headers).status_code == 200

    forged = jwt.encode(
        {
            "sub": "1",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=30),
        },
        "khoa-gia-mao",
        algorithm=ALGORITHM,
    )

    response = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {forged}"},
    )

    assert response.status_code == 401


def test_expired_token_is_refused(client):
    register_and_login(client, "b@example.com", "candidate")

    expired = jwt.encode(
        {
            "sub": "1",
            "exp": datetime.now(timezone.utc) - timedelta(minutes=1),
        },
        SECRET_KEY,
        algorithm=ALGORITHM,
    )

    response = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {expired}"},
    )

    assert response.status_code == 401


def test_token_of_deleted_user_is_refused(client):
    # Token hợp lệ nhưng trỏ tới tài khoản không tồn tại.
    token = jwt.encode(
        {
            "sub": "9999",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=30),
        },
        SECRET_KEY,
        algorithm=ALGORITHM,
    )

    response = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401


def test_password_is_never_returned_or_stored_in_plain_text(client):
    response = client.post(
        "/auth/register",
        json={
            "email": "c@example.com",
            "password": TEST_PASSWORD,
            "role": "candidate",
        },
    )

    body = response.json()
    assert "password" not in body
    assert "hashed_password" not in body

    headers = {"Authorization": f"Bearer {client.post('/auth/login', json={'email': 'c@example.com', 'password': TEST_PASSWORD}).json()['access_token']}"}
    me = client.get("/auth/me", headers=headers).json()
    assert "hashed_password" not in me


def test_email_is_case_insensitive_on_login(client):
    client.post(
        "/auth/register",
        json={
            "email": "Mixed.Case@Example.com",
            "password": TEST_PASSWORD,
            "role": "candidate",
        },
    )

    response = client.post(
        "/auth/login",
        json={"email": "mixed.case@example.com", "password": TEST_PASSWORD},
    )

    assert response.status_code == 200


def test_wrong_password_is_refused(client):
    register_and_login(client, "d@example.com", "candidate")

    response = client.post(
        "/auth/login",
        json={"email": "d@example.com", "password": "SaiMatKhau123!"},
    )

    assert response.status_code == 401
