"""Các hàm dựng dữ liệu dùng chung cho nhiều file kiểm thử."""

import pymupdf
from sqlalchemy import select

from app.models import User, UserRole


TEST_PASSWORD = "Password123!"


def register(client, email: str, role: str):
    return client.post(
        "/auth/register",
        json={"email": email, "password": TEST_PASSWORD, "role": role},
    )


def login_headers(client, email: str) -> dict[str, str]:
    response = client.post(
        "/auth/login",
        json={"email": email, "password": TEST_PASSWORD},
    )

    return {
        "Authorization": f"Bearer {response.json()['access_token']}"
    }


def register_and_login(client, email: str, role: str) -> dict[str, str]:
    register(client, email, role)

    return login_headers(client, email)


# Đăng ký công khai không cho tạo admin, nên phải nâng quyền trực tiếp
# trong database giống như script create_admin.py làm.
def create_admin(client, session_factory, email: str) -> dict[str, str]:
    register(client, email, "candidate")

    database_session = session_factory()

    try:
        user = database_session.scalar(
            select(User).where(User.email == email)
        )
        user.role = UserRole.ADMIN.value
        database_session.commit()
    finally:
        database_session.close()

    return login_headers(client, email)


def create_employer(
    client,
    email: str,
    company_name: str = "Acme Co",
) -> dict[str, str]:
    headers = register_and_login(client, email, "employer")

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
    title: str = "Business Analyst",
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

    assert response.status_code == 201, response.text

    return response.json()["id"]


def create_employer_with_job(
    client,
    email: str,
    company_name: str = "Acme Co",
) -> tuple[dict[str, str], int]:
    headers = create_employer(client, email, company_name)
    job_id = create_job(
        client,
        headers,
        location="Hà Nội",
        employment_type="Toàn thời gian",
    )

    return headers, job_id


def create_candidate_and_apply(
    client,
    email: str,
    job_id: int,
) -> tuple[dict[str, str], int]:
    headers = create_candidate(client, email)

    return headers, apply_to_job(client, headers, job_id)


def create_candidate(
    client,
    email: str,
    full_name: str = "Nguyen Van A",
) -> dict[str, str]:
    headers = register_and_login(client, email, "candidate")

    client.put(
        "/candidate/profile",
        json={
            "full_name": full_name,
            "phone": None,
            "location": None,
            "bio": None,
        },
        headers=headers,
    )

    return headers


def apply_to_job(client, headers: dict[str, str], job_id: int) -> int:
    response = client.post(
        f"/candidate/applications/{job_id}",
        headers=headers,
    )

    assert response.status_code == 201, response.text

    return response.json()["id"]


def set_user_active(
    client,
    admin_headers: dict[str, str],
    email: str,
    is_active: bool,
) -> None:
    users = client.get("/admin/users", headers=admin_headers).json()
    target = next(user for user in users if user["email"] == email)

    client.put(
        f"/admin/users/{target['id']}/status",
        json={"is_active": is_active},
        headers=admin_headers,
    )


def pause_job(
    client,
    headers: dict[str, str],
    job_id: int,
    is_active: bool = False,
) -> None:
    client.put(
        f"/employer/jobs/{job_id}",
        json={
            "title": "Business Analyst",
            "description": "Mo ta cong viec",
            "requirements": "Yeu cau ung vien",
            "location": "Hà Nội",
            "employment_type": "Toàn thời gian",
            "is_active": is_active,
        },
        headers=headers,
    )


# ---------------------------------------------------------------------------
# Tạo file PDF giả ngay trong test. Không bao giờ dùng CV thật.
# ---------------------------------------------------------------------------

# PDF một trang có chữ.
def build_pdf_bytes(text: str = "Nguyen Van A\nBusiness Analyst") -> bytes:
    document = pymupdf.open()
    page = document.new_page()

    if text:
        page.insert_text((72, 72), text)

    pdf_bytes = document.tobytes()
    document.close()

    return pdf_bytes


# PDF một trang trắng, không có chữ nào, giống CV dạng ảnh scan.
def build_pdf_without_text_bytes() -> bytes:
    return build_pdf_bytes("")


# PDF chỉ chứa ảnh chụp của các dòng chữ, không có lớp văn bản, giống CV
# scan. Mỗi phần tử của pages là nội dung một trang.
def build_image_only_pdf_bytes(
    pages: list[str] | None = None,
    dpi: int = 150,
) -> bytes:
    if pages is None:
        pages = ["Nguyen Van A\nBusiness Analyst\nSkills: Python, SQL, Excel"]

    output = pymupdf.open()

    for text in pages:
        source = pymupdf.open()
        source_page = source.new_page()
        source_page.insert_text((72, 90), text, fontsize=16)
        # Lưu ảnh dạng JPEG như máy scan thật, để file không vượt 5 MB.
        image = source_page.get_pixmap(dpi=dpi).tobytes("jpg", jpg_quality=85)
        source.close()

        page = output.new_page()
        page.insert_image(page.rect, stream=image)

    pdf_bytes = output.tobytes()
    output.close()

    return pdf_bytes


# PDF hợp lệ nhưng cần mật khẩu mới mở được.
def build_encrypted_pdf_bytes(password: str = "mat-khau") -> bytes:
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), "Nguyen Van A")

    pdf_bytes = document.tobytes(
        encryption=pymupdf.PDF_ENCRYPT_AES_256,
        user_pw=password,
        owner_pw=password,
    )
    document.close()

    return pdf_bytes


# File hỏng: có header PDF nhưng phần nội dung không đọc được.
def build_broken_pdf_bytes() -> bytes:
    return b"%PDF-1.7\nnoi dung bi hong khong phai cau truc PDF"
