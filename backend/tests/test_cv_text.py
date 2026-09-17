"""Kiểm thử phần đọc văn bản từ PDF bằng PyMuPDF.

Tất cả file PDF trong file này được tạo ngay lúc chạy test, không dùng CV thật.
"""

from app.cv_text import (
    MAX_TEXT_LENGTH,
    STATUS_COMPLETED,
    STATUS_ENCRYPTED,
    STATUS_FAILED,
    STATUS_NO_TEXT,
    extract_text_from_pdf,
    normalize_text,
)
from tests.helpers import (
    build_broken_pdf_bytes,
    build_encrypted_pdf_bytes,
    build_pdf_bytes,
    build_pdf_without_text_bytes,
)


def test_pdf_with_text_is_read_successfully():
    pdf_bytes = build_pdf_bytes("Nguyen Van A\nBusiness Analyst")

    text, status = extract_text_from_pdf(pdf_bytes)

    assert status == STATUS_COMPLETED
    assert "Nguyen Van A" in text
    assert "Business Analyst" in text


def test_pdf_without_text_returns_no_text():
    text, status = extract_text_from_pdf(build_pdf_without_text_bytes())

    assert status == STATUS_NO_TEXT
    assert text == ""


def test_pdf_with_password_returns_encrypted():
    text, status = extract_text_from_pdf(build_encrypted_pdf_bytes())

    assert status == STATUS_ENCRYPTED
    assert text == ""


def test_broken_pdf_returns_failed():
    text, status = extract_text_from_pdf(build_broken_pdf_bytes())

    assert status == STATUS_FAILED
    assert text == ""


def test_file_that_is_not_pdf_returns_failed():
    text, status = extract_text_from_pdf(b"day khong phai file PDF")

    assert status == STATUS_FAILED
    assert text == ""


def test_empty_file_returns_failed():
    text, status = extract_text_from_pdf(b"")

    assert status == STATUS_FAILED
    assert text == ""


def test_text_from_many_pages_is_joined():
    pdf_bytes = build_pdf_bytes("Trang mot")

    # Ghép thêm một trang nữa vào cùng một file PDF.
    import pymupdf

    document = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    second_page = document.new_page()
    second_page.insert_text((72, 72), "Trang hai")
    two_page_bytes = document.tobytes()
    document.close()

    text, status = extract_text_from_pdf(two_page_bytes)

    assert status == STATUS_COMPLETED
    assert "Trang mot" in text
    assert "Trang hai" in text


def test_normalize_text_removes_extra_blank_lines_and_spaces():
    result = normalize_text("  Dong mot   \n\n\n\n  Dong hai  \n\n")

    assert result == "Dong mot\n\n  Dong hai"


def test_normalize_text_limits_length():
    result = normalize_text("a" * (MAX_TEXT_LENGTH + 500))

    assert len(result) == MAX_TEXT_LENGTH
