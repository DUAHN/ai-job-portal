"""Kiểm thử phần kiểm tra và lưu file CV trên đĩa."""

from pathlib import Path

import pytest

from app import config, cv_storage


# Thư mục upload tạm cho từng test, không đụng vào thư mục uploads thật.
@pytest.fixture()
def upload_dir(tmp_path, monkeypatch):
    directory = tmp_path / "cvs"
    monkeypatch.setattr(config, "CV_UPLOAD_DIR", directory)

    return directory


def test_extension_check_accepts_pdf_and_ignores_case():
    assert cv_storage.is_allowed_extension("CV.PDF") is True
    assert cv_storage.is_allowed_extension("cv.pdf") is True


def test_extension_check_rejects_other_files():
    assert cv_storage.is_allowed_extension("cv.docx") is False
    assert cv_storage.is_allowed_extension("cv") is False
    assert cv_storage.is_allowed_extension(None) is False


def test_content_type_check_accepts_pdf_with_charset():
    assert cv_storage.is_allowed_content_type("application/pdf") is True
    assert (
        cv_storage.is_allowed_content_type("application/pdf; charset=utf-8")
        is True
    )


def test_content_type_check_rejects_other_types():
    assert cv_storage.is_allowed_content_type("image/png") is False
    assert cv_storage.is_allowed_content_type(None) is False


def test_size_check_rejects_empty_and_oversized_files():
    assert cv_storage.is_allowed_size(0) is False
    assert cv_storage.is_allowed_size(1024) is True
    assert cv_storage.is_allowed_size(config.CV_MAX_SIZE_BYTES) is True
    assert cv_storage.is_allowed_size(config.CV_MAX_SIZE_BYTES + 1) is False


def test_magic_bytes_detect_file_renamed_to_pdf():
    assert cv_storage.looks_like_pdf(b"%PDF-1.7\n...") is True
    assert cv_storage.looks_like_pdf(b"PK\x03\x04") is False
    assert cv_storage.looks_like_pdf(b"") is False


def test_original_filename_keeps_only_the_file_name():
    assert (
        cv_storage.clean_original_filename(r"C:\Users\Test\Desktop\cv.pdf")
        == "cv.pdf"
    )
    assert (
        cv_storage.clean_original_filename("../../etc/passwd.pdf")
        == "passwd.pdf"
    )
    assert cv_storage.clean_original_filename(None) == "cv.pdf"
    assert cv_storage.clean_original_filename("   ") == "cv.pdf"


def test_stored_filename_is_random_and_keeps_extension():
    first = cv_storage.build_stored_filename(".pdf")
    second = cv_storage.build_stored_filename(".pdf")

    assert first != second
    assert first.endswith(".pdf")


def test_save_creates_directory_and_writes_file(upload_dir):
    file_path = cv_storage.save_cv_file(b"%PDF-1.7 noi dung")

    saved = Path(file_path)

    assert saved.is_file()
    assert saved.parent == upload_dir
    assert saved.read_bytes() == b"%PDF-1.7 noi dung"

    # Tên file lưu trên đĩa không chứa tên người dùng gửi lên.
    assert saved.name.endswith(".pdf")
    assert len(saved.stem) == 32


def test_read_returns_content_and_none_when_missing(upload_dir):
    file_path = cv_storage.save_cv_file(b"%PDF-1.7 noi dung")

    assert cv_storage.read_cv_file(file_path) == b"%PDF-1.7 noi dung"
    assert cv_storage.read_cv_file(str(upload_dir / "khong-ton-tai.pdf")) is None


def test_delete_removes_file_and_ignores_missing_file(upload_dir):
    file_path = cv_storage.save_cv_file(b"%PDF-1.7 noi dung")

    cv_storage.delete_cv_file(file_path)

    assert Path(file_path).exists() is False

    # Gọi lần thứ hai không được gây lỗi.
    cv_storage.delete_cv_file(file_path)
