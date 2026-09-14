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


# Mỗi lần chạy dùng một database SQLite riêng trong bộ nhớ.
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


# Tạo một nhà tuyển dụng kèm hồ sơ doanh nghiệp và trả về header xác thực.
def create_employer(client, email: str, company_name: str) -> dict[str, str]:
    client.post(
        "/auth/register",
        json={
            "email": email,
            "password": "Password123!",
            "role": "employer",
        },
    )

    login_response = client.post(
        "/auth/login",
        json={"email": email, "password": "Password123!"},
    )
    headers = {
        "Authorization": f"Bearer {login_response.json()['access_token']}"
    }

    client.put(
        "/employer/profile",
        json={
            "company_name": company_name,
            "website": None,
            "location": None,
            "description": None,
        },
        headers=headers,
    )

    return headers


def create_job(
    client,
    headers: dict[str, str],
    title: str,
    location: str | None = None,
    employment_type: str | None = None,
    description: str = "Mo ta cong viec",
    requirements: str = "Yeu cau ung vien",
) -> int:
    response = client.post(
        "/employer/jobs",
        json={
            "title": title,
            "description": description,
            "requirements": requirements,
            "location": location,
            "employment_type": employment_type,
        },
        headers=headers,
    )

    assert response.status_code == 201

    return response.json()["id"]


def test_search_matches_title_and_company(client):
    headers = create_employer(client, "hr@acme.example.com", "Acme Technology")
    create_job(client, headers, "Business Analyst")
    create_job(client, headers, "Frontend Developer")

    by_title = client.get("/jobs", params={"q": "analyst"})
    assert by_title.status_code == 200
    assert by_title.json()["total"] == 1
    assert by_title.json()["items"][0]["title"] == "Business Analyst"

    # Từ khóa cũng phải khớp với tên doanh nghiệp.
    by_company = client.get("/jobs", params={"q": "acme"})
    assert by_company.json()["total"] == 2

    no_result = client.get("/jobs", params={"q": "khong-co-gi"})
    assert no_result.json()["total"] == 0
    assert no_result.json()["items"] == []


def test_search_looks_into_description_and_requirements(client):
    headers = create_employer(client, "hr@beta.example.com", "Beta Group")
    create_job(
        client,
        headers,
        "Data Analyst",
        description="Lam viec voi SQL va Power BI",
        requirements="Biet Python co ban",
    )

    assert client.get("/jobs", params={"q": "power bi"}).json()["total"] == 1
    assert client.get("/jobs", params={"q": "python"}).json()["total"] == 1


def test_filter_by_location_and_employment_type(client):
    headers = create_employer(client, "hr@gamma.example.com", "Gamma Corp")
    create_job(client, headers, "BA Ha Noi", "Hà Nội", "Toàn thời gian")
    create_job(client, headers, "BA Da Nang", "Đà Nẵng", "Toàn thời gian")
    create_job(client, headers, "BA thuc tap", "Hà Nội", "Bán thời gian")

    by_location = client.get("/jobs", params={"location": "Hà Nội"})
    assert by_location.json()["total"] == 2

    by_type = client.get("/jobs", params={"employment_type": "Bán thời gian"})
    assert by_type.json()["total"] == 1

    combined = client.get(
        "/jobs",
        params={"location": "Hà Nội", "employment_type": "Toàn thời gian"},
    )
    assert combined.json()["total"] == 1
    assert combined.json()["items"][0]["title"] == "BA Ha Noi"


def test_pagination_splits_results(client):
    headers = create_employer(client, "hr@delta.example.com", "Delta JSC")

    for index in range(12):
        create_job(client, headers, f"Cong viec {index}")

    first_page = client.get("/jobs", params={"page_size": 5}).json()
    assert first_page["total"] == 12
    assert first_page["total_pages"] == 3
    assert first_page["page"] == 1
    assert len(first_page["items"]) == 5

    last_page = client.get(
        "/jobs",
        params={"page": 3, "page_size": 5},
    ).json()
    assert len(last_page["items"]) == 2

    # Trang vượt quá số trang hiện có thì trả về danh sách rỗng, không lỗi.
    empty_page = client.get(
        "/jobs",
        params={"page": 9, "page_size": 5},
    ).json()
    assert empty_page["items"] == []
    assert empty_page["total"] == 12

    # Các trang không được trùng công việc với nhau.
    first_ids = {job["id"] for job in first_page["items"]}
    second_ids = {
        job["id"]
        for job in client.get(
            "/jobs",
            params={"page": 2, "page_size": 5},
        ).json()["items"]
    }
    assert first_ids.isdisjoint(second_ids)


def test_paused_jobs_are_hidden_from_search_and_filters(client):
    headers = create_employer(client, "hr@epsilon.example.com", "Epsilon Ltd")
    job_id = create_job(client, headers, "BA tam dung", "Cần Thơ", "Bán thời gian")
    create_job(client, headers, "BA dang tuyen", "Hà Nội", "Toàn thời gian")

    client.put(
        f"/employer/jobs/{job_id}",
        json={
            "title": "BA tam dung",
            "description": "Mo ta cong viec",
            "requirements": "Yeu cau ung vien",
            "location": "Cần Thơ",
            "employment_type": "Bán thời gian",
            "is_active": False,
        },
        headers=headers,
    )

    assert client.get("/jobs").json()["total"] == 1
    assert client.get("/jobs", params={"q": "tam dung"}).json()["total"] == 0

    options = client.get("/jobs/filters").json()
    assert "Cần Thơ" not in options["locations"]
    assert "Hà Nội" in options["locations"]
    assert "Bán thời gian" not in options["employment_types"]


def test_filter_options_are_sorted_and_unique(client):
    headers = create_employer(client, "hr@zeta.example.com", "Zeta Co")
    create_job(client, headers, "Job 1", "Hà Nội", "Toàn thời gian")
    create_job(client, headers, "Job 2", "Hà Nội", "Toàn thời gian")
    create_job(client, headers, "Job 3", "Đà Nẵng", "Bán thời gian")
    create_job(client, headers, "Job 4", None, None)

    options = client.get("/jobs/filters").json()

    # Thứ tự bám theo danh sách chuẩn trong app/job_options.py.
    assert options["locations"] == ["Hà Nội", "Đà Nẵng"]
    assert options["employment_types"] == ["Toàn thời gian", "Bán thời gian"]


def test_invalid_paging_values_are_rejected(client):
    assert client.get("/jobs", params={"page": 0}).status_code == 422
    assert client.get("/jobs", params={"page_size": 0}).status_code == 422
    assert client.get("/jobs", params={"page_size": 500}).status_code == 422


def test_filters_route_is_not_read_as_a_job_id(client):
    # /jobs/filters phải được khai báo trước /jobs/{job_id}.
    response = client.get("/jobs/filters")

    assert response.status_code == 200
    assert "locations" in response.json()


def test_job_options_endpoint_lists_fixed_values(client):
    response = client.get("/job-options")

    assert response.status_code == 200

    options = response.json()
    assert "Hà Nội" in options["locations"]
    assert "TP. Hồ Chí Minh" in options["locations"]
    assert options["employment_types"] == [
        "Toàn thời gian",
        "Bán thời gian",
    ]


def test_job_rejects_values_outside_the_dropdown(client):
    headers = create_employer(client, "hr@eta.example.com", "Eta Corp")

    bad_location = client.post(
        "/employer/jobs",
        json={
            "title": "BA",
            "description": "Mo ta",
            "requirements": "Yeu cau",
            "location": "Sao Hoa",
            "employment_type": "Toàn thời gian",
        },
        headers=headers,
    )
    assert bad_location.status_code == 422

    bad_employment_type = client.post(
        "/employer/jobs",
        json={
            "title": "BA",
            "description": "Mo ta",
            "requirements": "Yeu cau",
            "location": "Hà Nội",
            "employment_type": "Thực tập",
        },
        headers=headers,
    )
    assert bad_employment_type.status_code == 422


def test_job_accepts_values_from_the_dropdown(client):
    headers = create_employer(client, "hr@theta.example.com", "Theta Corp")

    response = client.post(
        "/employer/jobs",
        json={
            "title": "Business Analyst",
            "description": "Mo ta",
            "requirements": "Yeu cau",
            "location": "Hà Nội",
            "employment_type": "Bán thời gian",
        },
        headers=headers,
    )

    assert response.status_code == 201
    assert response.json()["location"] == "Hà Nội"
    assert response.json()["employment_type"] == "Bán thời gian"


def test_empty_location_and_employment_type_become_null(client):
    headers = create_employer(client, "hr@iota.example.com", "Iota Corp")

    response = client.post(
        "/employer/jobs",
        json={
            "title": "BA khong dia diem",
            "description": "Mo ta",
            "requirements": "Yeu cau",
            "location": "",
            "employment_type": "",
        },
        headers=headers,
    )

    assert response.status_code == 201
    assert response.json()["location"] is None
    assert response.json()["employment_type"] is None
