import os

# Khóa này chỉ dùng trong môi trường kiểm thử.
os.environ.setdefault(
    "SECRET_KEY",
    "test-secret-key-not-for-production",
)

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


@pytest.fixture()
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        database_session = TestingSessionLocal()

        try:
            yield database_session
        finally:
            database_session.close()

    previous_override = app.dependency_overrides.get(get_db)
    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    if previous_override is None:
        app.dependency_overrides.pop(get_db, None)
    else:
        app.dependency_overrides[get_db] = previous_override

    Base.metadata.drop_all(bind=engine)


def register_and_login(client, email: str, role: str) -> dict[str, str]:
    client.post(
        "/auth/register",
        json={"email": email, "password": "Password123!", "role": role},
    )

    login_response = client.post(
        "/auth/login",
        json={"email": email, "password": "Password123!"},
    )

    return {
        "Authorization": f"Bearer {login_response.json()['access_token']}"
    }


def test_short_password_is_rejected_on_register(client):
    response = client.post(
        "/auth/register",
        json={
            "email": "short@example.com",
            "password": "1234567",
            "role": "candidate",
        },
    )

    assert response.status_code == 422


def test_candidate_name_cannot_be_only_spaces(client):
    headers = register_and_login(client, "a@example.com", "candidate")

    response = client.put(
        "/candidate/profile",
        json={
            "full_name": "   ",
            "phone": None,
            "location": None,
            "bio": None,
        },
        headers=headers,
    )

    assert response.status_code == 422


def test_candidate_fields_are_trimmed(client):
    headers = register_and_login(client, "b@example.com", "candidate")

    response = client.put(
        "/candidate/profile",
        json={
            "full_name": "  Nguyen Van A  ",
            "phone": "  0901234567  ",
            "location": "   ",
            "bio": "  Sinh vien  ",
        },
        headers=headers,
    )

    assert response.status_code == 200

    profile = response.json()
    assert profile["full_name"] == "Nguyen Van A"
    assert profile["phone"] == "0901234567"
    # Chuỗi chỉ có khoảng trắng được coi như không nhập.
    assert profile["location"] is None
    assert profile["bio"] == "Sinh vien"


def test_invalid_phone_is_rejected(client):
    headers = register_and_login(client, "c@example.com", "candidate")

    for bad_phone in ["abc", "090", "0" * 25]:
        response = client.put(
            "/candidate/profile",
            json={
                "full_name": "Nguyen Van A",
                "phone": bad_phone,
                "location": None,
                "bio": None,
            },
            headers=headers,
        )

        assert response.status_code == 422, bad_phone


def test_valid_phone_formats_are_accepted(client):
    headers = register_and_login(client, "d@example.com", "candidate")

    for good_phone in ["0901234567", "+84 901 234 567", "(024) 3825-1234"]:
        response = client.put(
            "/candidate/profile",
            json={
                "full_name": "Nguyen Van A",
                "phone": good_phone,
                "location": None,
                "bio": None,
            },
            headers=headers,
        )

        assert response.status_code == 200, good_phone


def test_website_must_have_a_protocol(client):
    headers = register_and_login(client, "hr@example.com", "employer")

    rejected = client.put(
        "/employer/profile",
        json={
            "company_name": "Acme Co",
            "website": "example.com",
            "location": None,
            "description": None,
        },
        headers=headers,
    )
    assert rejected.status_code == 422

    accepted = client.put(
        "/employer/profile",
        json={
            "company_name": "Acme Co",
            "website": "https://example.com",
            "location": None,
            "description": None,
        },
        headers=headers,
    )
    assert accepted.status_code == 200


def test_company_name_cannot_be_only_spaces(client):
    headers = register_and_login(client, "hr2@example.com", "employer")

    response = client.put(
        "/employer/profile",
        json={
            "company_name": "  ",
            "website": None,
            "location": None,
            "description": None,
        },
        headers=headers,
    )

    assert response.status_code == 422


def test_job_text_fields_cannot_be_only_spaces(client):
    headers = register_and_login(client, "hr3@example.com", "employer")
    client.put(
        "/employer/profile",
        json={
            "company_name": "Acme Co",
            "website": None,
            "location": None,
            "description": None,
        },
        headers=headers,
    )

    base = {
        "title": "Business Analyst",
        "description": "Phan tich nghiep vu",
        "requirements": "Biet ve BA",
        "location": "Hà Nội",
        "employment_type": "Toàn thời gian",
    }

    for field in ["title", "description", "requirements"]:
        response = client.post(
            "/employer/jobs",
            json={**base, field: "   "},
            headers=headers,
        )

        assert response.status_code == 422, field


def test_job_text_fields_are_trimmed(client):
    headers = register_and_login(client, "hr4@example.com", "employer")
    client.put(
        "/employer/profile",
        json={
            "company_name": "Acme Co",
            "website": None,
            "location": None,
            "description": None,
        },
        headers=headers,
    )

    response = client.post(
        "/employer/jobs",
        json={
            "title": "  Business Analyst  ",
            "description": "  Phan tich nghiep vu  ",
            "requirements": "  Biet ve BA  ",
            "location": "Hà Nội",
            "employment_type": "Toàn thời gian",
        },
        headers=headers,
    )

    assert response.status_code == 201
    assert response.json()["title"] == "Business Analyst"
    assert response.json()["description"] == "Phan tich nghiep vu"
