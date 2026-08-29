import os

# Khóa này chỉ dùng trong môi trường kiểm thử.
os.environ.setdefault(
    "SECRET_KEY",
    "test-secret-key-not-for-production",
)

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


# Database SQLite tạm chỉ tồn tại trong bộ nhớ khi chạy test.
test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine,
)

Base.metadata.create_all(bind=test_engine)


# Thay database thật bằng database kiểm thử.
def override_get_db():
    database_session = TestingSessionLocal()

    try:
        yield database_session
    finally:
        database_session.close()


app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


def test_authentication_flow():
    registration_data = {
        "email": "test-candidate@example.com",
        "password": "Password123!",
        "role": "candidate",
    }

    register_response = client.post(
        "/auth/register",
        json=registration_data,
    )
    assert register_response.status_code == 201
    assert "hashed_password" not in register_response.json()

    duplicate_response = client.post(
        "/auth/register",
        json=registration_data,
    )
    assert duplicate_response.status_code == 409

    login_response = client.post(
        "/auth/login",
        json={
            "email": registration_data["email"],
            "password": registration_data["password"],
        },
    )
    assert login_response.status_code == 200

    access_token = login_response.json()["access_token"]

    current_user_response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {access_token}",
        },
    )
    assert current_user_response.status_code == 200

    authorization_headers = {
        "Authorization": f"Bearer {access_token}",
    }

    missing_profile_response = client.get(
        "/candidate/profile",
        headers=authorization_headers,
    )
    assert missing_profile_response.status_code == 404

    profile_data = {
        "full_name": "Nguyen Van An",
        "phone": "0901234567",
        "location": "Ha Noi",
        "bio": "Backend developer",
    }

    update_profile_response = client.put(
        "/candidate/profile",
        json=profile_data,
        headers=authorization_headers,
    )
    assert update_profile_response.status_code == 200
    assert update_profile_response.json()["full_name"] == "Nguyen Van An"
    assert update_profile_response.json()["user_id"] > 0

    read_profile_response = client.get(
        "/candidate/profile",
        headers=authorization_headers,
    )
    assert read_profile_response.status_code == 200
    assert read_profile_response.json()["location"] == "Ha Noi"

    employer_registration_data = {
        "email": "test-employer@example.com",
        "password": "Password123!",
        "role": "employer",
    }

    employer_register_response = client.post(
        "/auth/register",
        json=employer_registration_data,
    )
    assert employer_register_response.status_code == 201

    employer_login_response = client.post(
        "/auth/login",
        json={
            "email": employer_registration_data["email"],
            "password": employer_registration_data["password"],
        },
    )
    assert employer_login_response.status_code == 200

    employer_token = employer_login_response.json()["access_token"]

    forbidden_profile_response = client.put(
        "/candidate/profile",
        json=profile_data,
        headers={
            "Authorization": f"Bearer {employer_token}",
        },
    )
    assert forbidden_profile_response.status_code == 403

    employer_headers = {
        "Authorization": f"Bearer {employer_token}",
    }

    missing_employer_profile_response = client.get(
        "/employer/profile",
        headers=employer_headers,
    )
    assert missing_employer_profile_response.status_code == 404

    employer_profile_data = {
        "company_name": "Example Technology",
        "website": "https://example.com",
        "location": "Ho Chi Minh City",
        "description": "Software development company",
    }

    update_employer_profile_response = client.put(
        "/employer/profile",
        json=employer_profile_data,
        headers=employer_headers,
    )
    assert update_employer_profile_response.status_code == 200
    assert (
        update_employer_profile_response.json()["company_name"]
        == "Example Technology"
    )

    read_employer_profile_response = client.get(
        "/employer/profile",
        headers=employer_headers,
    )
    assert read_employer_profile_response.status_code == 200
    assert (
        read_employer_profile_response.json()["website"]
        == "https://example.com"
    )

    forbidden_employer_profile_response = client.put(
        "/employer/profile",
        json=employer_profile_data,
        headers=authorization_headers,
    )
    assert forbidden_employer_profile_response.status_code == 403

    wrong_password_response = client.post(
        "/auth/login",
        json={
            "email": registration_data["email"],
            "password": "WrongPass123!",
        },
    )
    assert wrong_password_response.status_code == 401