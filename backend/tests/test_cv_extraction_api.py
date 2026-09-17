"""Kiểm thử API trích xuất thông tin có cấu trúc từ CV.

Văn bản CV và file PDF dùng ở đây đều được tạo ngay trong test,
không dùng CV thật và không chứa dữ liệu cá nhân của ai.
"""

from sqlalchemy import select

from app.cv_extract import EXTRACTION_MODEL_NAME
from app.models import CVExtraction
from tests.helpers import (
    build_pdf_bytes,
    build_pdf_without_text_bytes,
    create_admin,
    create_candidate,
    create_employer,
    register_and_login,
    set_user_active,
)


# Nội dung CV giả, đủ các mục để kiểm tra kết quả trích xuất.
FAKE_CV_TEXT = """NGUYEN VAN A
MUC TIEU NGHE NGHIEP
Sinh vien nam cuoi nganh Cong nghe thong tin, mong muon tro thanh
chuyen vien phan tich nghiep vu.

HOC VAN
Truong Dai hoc Cong nghe ABC, Cu nhan Cong nghe thong tin
2021 - 2025

KINH NGHIEM
Cong ty TNHH Phan mem XYZ - Thuc tap sinh phan tich nghiep vu
06/2024 - 09/2024
Thu thap yeu cau va viet tai lieu dac ta.

KY NANG
Python, SQL, Figma, Jira
"""


# Gửi file CV lên API upload giống như trình duyệt gửi form.
def upload_cv(client, headers: dict[str, str], content: bytes | None = None):
    if content is None:
        content = build_pdf_bytes(FAKE_CV_TEXT)

    return client.post(
        "/candidate/cv",
        files={"file": ("cv.pdf", content, "application/pdf")},
        headers=headers,
    )


# Đếm số bản ghi trích xuất đang có trong database.
def count_extractions(session_factory) -> int:
    with session_factory() as database_session:
        return len(list(database_session.scalars(select(CVExtraction))))


# Tải CV lên là có ngay kết quả trích xuất, không phải bấm thêm nút nào.
def test_upload_creates_extraction(client):
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)

    response = client.get("/candidate/cv/extraction", headers=headers)

    assert response.status_code == 200, response.text

    body = response.json()

    assert body["model_name"] == EXTRACTION_MODEL_NAME
    assert "Python" in body["skills"]
    assert "SQL" in body["skills"]


# Kết quả trích xuất gắn đúng với CV hiện tại của ứng viên.
def test_extraction_belongs_to_current_cv(client):
    headers = create_candidate(client, "ungvien@example.com")
    cv_id = upload_cv(client, headers).json()["id"]

    body = client.get("/candidate/cv/extraction", headers=headers).json()

    assert body["cv_id"] == cv_id


# Mục học vấn được tách ra từ văn bản CV.
def test_extraction_returns_education(client):
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)

    education = client.get(
        "/candidate/cv/extraction",
        headers=headers,
    ).json()["education"]

    assert len(education) == 1
    assert set(education[0]) == {
        "institution",
        "degree",
        "time_period",
        "details",
    }
    assert "Dai hoc Cong nghe ABC" in education[0]["institution"]


# Mục kinh nghiệm được tách ra từ văn bản CV.
def test_extraction_returns_experience(client):
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)

    experience = client.get(
        "/candidate/cv/extraction",
        headers=headers,
    ).json()["experience"]

    assert len(experience) == 1
    assert set(experience[0]) == {
        "position",
        "company",
        "time_period",
        "details",
    }
    assert experience[0]["time_period"] == "06/2024 - 09/2024"


# Phần tóm tắt lấy từ mục mục tiêu nghề nghiệp.
def test_extraction_returns_summary(client):
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)

    body = client.get("/candidate/cv/extraction", headers=headers).json()

    assert body["professional_summary"] is not None
    assert "phan tich nghiep vu" in body["professional_summary"].lower()


# CV dạng ảnh không có chữ vẫn có bản ghi nhưng nội dung rỗng.
def test_extraction_of_cv_without_text_is_empty(client):
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers, build_pdf_without_text_bytes())

    body = client.get("/candidate/cv/extraction", headers=headers).json()

    assert body["skills"] == []
    assert body["education"] == []
    assert body["experience"] == []
    assert body["professional_summary"] is None
    assert body["model_name"] == EXTRACTION_MODEL_NAME


# Trích xuất lại cho kết quả mới và không tạo thêm bản ghi thứ hai.
def test_rerun_extraction_replaces_previous_result(
    client,
    session_factory,
):
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)

    first = client.get("/candidate/cv/extraction", headers=headers).json()
    response = client.post("/candidate/cv/extraction", headers=headers)

    assert response.status_code == 200, response.text

    second = response.json()

    assert second["cv_id"] == first["cv_id"]
    assert second["model_name"] == EXTRACTION_MODEL_NAME
    assert second["skills"] == first["skills"]
    assert count_extractions(session_factory) == 1


# CV cũ chưa từng được trích xuất thì gọi API trích xuất lại là có kết quả.
def test_extraction_can_be_created_for_existing_cv(
    client,
    session_factory,
):
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)

    # Giả lập CV được tải lên trước khi có tính năng trích xuất.
    with session_factory() as database_session:
        extraction = database_session.scalar(select(CVExtraction))
        database_session.delete(extraction)
        database_session.commit()

    assert client.get(
        "/candidate/cv/extraction",
        headers=headers,
    ).status_code == 404

    assert client.post(
        "/candidate/cv/extraction",
        headers=headers,
    ).status_code == 200
    assert count_extractions(session_factory) == 1


# Tải CV mới thì kết quả trích xuất cũ bị thay thế theo.
def test_uploading_new_cv_replaces_extraction(client, session_factory):
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)

    new_cv_id = upload_cv(client, headers).json()["id"]
    body = client.get("/candidate/cv/extraction", headers=headers).json()

    assert body["cv_id"] == new_cv_id
    assert count_extractions(session_factory) == 1


# Xóa CV thì kết quả trích xuất cũng bị xóa theo.
def test_deleting_cv_deletes_extraction(client, session_factory):
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)

    assert client.delete(
        "/candidate/cv",
        headers=headers,
    ).status_code == 204
    assert count_extractions(session_factory) == 0
    assert client.get(
        "/candidate/cv/extraction",
        headers=headers,
    ).status_code == 404


# Chưa tải CV nào thì không có gì để xem hay trích xuất lại.
def test_extraction_without_cv_returns_404(client):
    headers = create_candidate(client, "ungvien@example.com")

    assert client.get(
        "/candidate/cv/extraction",
        headers=headers,
    ).status_code == 404
    assert client.post(
        "/candidate/cv/extraction",
        headers=headers,
    ).status_code == 404


# Chưa có hồ sơ ứng viên thì báo xung đột như các API CV khác.
def test_extraction_without_profile_returns_409(client):
    headers = register_and_login(client, "ungvien@example.com", "candidate")

    assert client.get(
        "/candidate/cv/extraction",
        headers=headers,
    ).status_code == 409


# Mỗi ứng viên chỉ thấy kết quả trích xuất của chính mình.
def test_candidate_sees_only_own_extraction(client):
    first_headers = create_candidate(client, "ungvien1@example.com")
    upload_cv(client, first_headers)

    second_headers = create_candidate(client, "ungvien2@example.com")
    upload_cv(client, second_headers, build_pdf_bytes("KY NANG\nDocker"))

    first_cv_id = client.get(
        "/candidate/cv",
        headers=first_headers,
    ).json()["id"]
    second_body = client.get(
        "/candidate/cv/extraction",
        headers=second_headers,
    ).json()

    assert second_body["cv_id"] != first_cv_id
    assert "Docker" in second_body["skills"]
    assert "Python" not in second_body["skills"]


# Nhà tuyển dụng không được dùng API của ứng viên.
def test_employer_cannot_use_extraction_api(client):
    headers = create_employer(client, "nhatuyendung@example.com")

    assert client.get(
        "/candidate/cv/extraction",
        headers=headers,
    ).status_code == 403
    assert client.post(
        "/candidate/cv/extraction",
        headers=headers,
    ).status_code == 403


# Chưa đăng nhập thì không xem được kết quả trích xuất.
def test_extraction_requires_login(client):
    assert client.get("/candidate/cv/extraction").status_code == 401
    assert client.post("/candidate/cv/extraction").status_code == 401


# Tài khoản bị khóa không dùng được API trích xuất, token bị từ chối.
def test_locked_account_cannot_use_extraction_api(client, session_factory):
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)

    admin_headers = create_admin(client, session_factory, "admin@example.com")
    set_user_active(client, admin_headers, "ungvien@example.com", False)

    assert client.get(
        "/candidate/cv/extraction",
        headers=headers,
    ).status_code == 401
