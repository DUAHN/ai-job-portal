"""Kiểm thử API CV của ứng viên.

Mọi file PDF dùng ở đây đều được tạo ngay trong test, không dùng CV thật.
"""

from pathlib import Path

from app import config
from tests.helpers import (
    build_broken_pdf_bytes,
    build_encrypted_pdf_bytes,
    build_pdf_bytes,
    build_pdf_without_text_bytes,
    create_candidate,
    create_employer,
    register_and_login,
)


# Gửi file lên API upload giống như trình duyệt gửi form.
def upload_cv(
    client,
    headers: dict[str, str],
    content: bytes | None = None,
    filename: str = "cv.pdf",
    content_type: str = "application/pdf",
):
    if content is None:
        content = build_pdf_bytes()

    return client.post(
        "/candidate/cv",
        files={"file": (filename, content, content_type)},
        headers=headers,
    )


def test_candidate_uploads_cv_and_text_is_extracted(client):
    headers = create_candidate(client, "ungvien@example.com")

    response = upload_cv(
        client,
        headers,
        build_pdf_bytes("Nguyen Van A\nBusiness Analyst"),
        filename="CV Nguyen Van A.pdf",
    )

    assert response.status_code == 201, response.text

    data = response.json()

    assert data["original_filename"] == "CV Nguyen Van A.pdf"
    assert data["processing_status"] == "completed"

    detail = client.get("/candidate/cv", headers=headers).json()

    assert "Business Analyst" in detail["extracted_text"]


def test_pdf_without_text_is_saved_with_no_text_status(client):
    headers = create_candidate(client, "scan@example.com")

    response = upload_cv(client, headers, build_pdf_without_text_bytes())

    assert response.status_code == 201
    assert response.json()["processing_status"] == "no_text"


def test_upload_replaces_the_previous_cv(client, cv_upload_dir):
    headers = create_candidate(client, "thaycv@example.com")

    upload_cv(client, headers, build_pdf_bytes("CV cu"))
    second = upload_cv(client, headers, build_pdf_bytes("CV moi")).json()

    # Chỉ còn đúng một file CV trên đĩa.
    assert len(list(Path(cv_upload_dir).glob("*.pdf"))) == 1

    detail = client.get("/candidate/cv", headers=headers).json()

    assert "CV moi" in detail["extracted_text"]
    assert detail["id"] == second["id"]


def test_candidate_without_profile_cannot_upload(client):
    headers = register_and_login(client, "chuahoso@example.com", "candidate")

    response = upload_cv(client, headers)

    assert response.status_code == 409


def test_employer_cannot_upload_cv(client):
    headers = create_employer(client, "nhatuyendung@example.com")

    response = upload_cv(client, headers)

    assert response.status_code == 403


def test_upload_requires_login(client):
    response = upload_cv(client, {})

    assert response.status_code == 401


def test_upload_rejects_wrong_extension(client):
    headers = create_candidate(client, "sai-duoi@example.com")

    response = upload_cv(
        client,
        headers,
        build_pdf_bytes(),
        filename="cv.docx",
    )

    assert response.status_code == 422


def test_upload_rejects_wrong_content_type(client):
    headers = create_candidate(client, "sai-mime@example.com")

    response = upload_cv(
        client,
        headers,
        build_pdf_bytes(),
        content_type="image/png",
    )

    assert response.status_code == 422


def test_upload_rejects_file_renamed_to_pdf(client):
    headers = create_candidate(client, "doi-duoi@example.com")

    response = upload_cv(client, headers, b"PK\x03\x04 day la file zip")

    assert response.status_code == 422


def test_upload_rejects_empty_file(client):
    headers = create_candidate(client, "rong@example.com")

    response = upload_cv(client, headers, b"")

    assert response.status_code == 422


def test_upload_rejects_file_over_size_limit(client, monkeypatch):
    headers = create_candidate(client, "qua-nang@example.com")

    monkeypatch.setattr(config, "CV_MAX_SIZE_BYTES", 1024)

    big_pdf = b"%PDF-1.7\n" + b"0" * 2048

    response = upload_cv(client, headers, big_pdf)

    assert response.status_code == 413


def test_upload_rejects_pdf_with_password(client):
    headers = create_candidate(client, "matkhau@example.com")

    response = upload_cv(client, headers, build_encrypted_pdf_bytes())

    assert response.status_code == 422


def test_upload_rejects_broken_pdf(client):
    headers = create_candidate(client, "hong@example.com")

    response = upload_cv(client, headers, build_broken_pdf_bytes())

    assert response.status_code == 422


def test_read_cv_returns_404_when_nothing_uploaded(client):
    headers = create_candidate(client, "chuaco@example.com")

    response = client.get("/candidate/cv", headers=headers)

    assert response.status_code == 404


def test_candidate_only_sees_own_cv(client):
    first_headers = create_candidate(client, "nguoi-mot@example.com")
    second_headers = create_candidate(client, "nguoi-hai@example.com")

    upload_cv(client, first_headers, build_pdf_bytes("CV cua nguoi mot"))

    response = client.get("/candidate/cv", headers=second_headers)

    assert response.status_code == 404


def test_download_returns_the_original_pdf(client):
    headers = create_candidate(client, "taive@example.com")
    pdf_bytes = build_pdf_bytes("Nguyen Van A")

    upload_cv(client, headers, pdf_bytes, filename="CV cua toi.pdf")

    response = client.get("/candidate/cv/file", headers=headers)

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content == pdf_bytes


def test_download_returns_404_when_nothing_uploaded(client):
    headers = create_candidate(client, "taive-rong@example.com")

    response = client.get("/candidate/cv/file", headers=headers)

    assert response.status_code == 404


def test_delete_removes_record_and_file(client, cv_upload_dir):
    headers = create_candidate(client, "xoa@example.com")

    upload_cv(client, headers)

    response = client.delete("/candidate/cv", headers=headers)

    assert response.status_code == 204
    assert client.get("/candidate/cv", headers=headers).status_code == 404
    assert list(Path(cv_upload_dir).glob("*.pdf")) == []


def test_delete_returns_404_when_nothing_uploaded(client):
    headers = create_candidate(client, "xoa-rong@example.com")

    response = client.delete("/candidate/cv", headers=headers)

    assert response.status_code == 404
