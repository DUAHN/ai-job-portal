"""Đọc nội dung văn bản từ file PDF bằng PyMuPDF.

Module này chỉ làm việc với dữ liệu trong bộ nhớ và không bao giờ báo lỗi
ra ngoài: mọi trường hợp PDF bất thường đều được quy về một trạng thái
xử lý để lưu vào cột processing_status của bảng cvs.

PDF không có lớp văn bản (CV scan, CV chụp ảnh) được đọc tiếp bằng OCR
(app/cv_ocr.py) nếu máy đã cài Tesseract.
"""

import re

import pymupdf

from app import cv_ocr


# Các trạng thái xử lý một file CV.
STATUS_PENDING = "pending"
STATUS_COMPLETED = "completed"
STATUS_COMPLETED_OCR = "completed_ocr"
STATUS_NO_TEXT = "no_text"
STATUS_ENCRYPTED = "encrypted"
STATUS_FAILED = "failed"

# Giới hạn số ký tự lưu vào database, đủ cho một CV rất dài.
MAX_TEXT_LENGTH = 200_000

# Nhiều dòng trống liên tiếp được rút lại còn một dòng trống.
BLANK_LINES_PATTERN = re.compile(r"\n{3,}")


# Bỏ khoảng trắng thừa ở cuối mỗi dòng và gom các dòng trống liên tiếp.
def normalize_text(raw_text: str) -> str:
    lines = [line.rstrip() for line in raw_text.splitlines()]
    cleaned = BLANK_LINES_PATTERN.sub("\n\n", "\n".join(lines)).strip()

    return cleaned[:MAX_TEXT_LENGTH]


# Trả về (nội dung văn bản, trạng thái xử lý).
#   completed      đọc được lớp văn bản của PDF
#   completed_ocr  PDF không có lớp văn bản, chữ được đọc bằng OCR
#   no_text        PDF mở được nhưng không lấy được chữ, kể cả bằng OCR
#   encrypted      PDF có mật khẩu
#   failed         file hỏng hoặc không phải PDF
def extract_text_from_pdf(content: bytes) -> tuple[str, str]:
    if not content:
        return "", STATUS_FAILED

    try:
        document = pymupdf.open(stream=content, filetype="pdf")
    except Exception:
        return "", STATUS_FAILED

    try:
        # PDF yêu cầu mật khẩu thì không thể đọc nội dung.
        if document.needs_pass:
            return "", STATUS_ENCRYPTED

        # PDF không có trang nào cũng coi như không có nội dung.
        if document.page_count == 0:
            return "", STATUS_NO_TEXT

        try:
            page_texts = [page.get_text() for page in document]
        except Exception:
            return "", STATUS_FAILED

        text = normalize_text("\n".join(page_texts))

        if text:
            return text, STATUS_COMPLETED

        # Không có lớp văn bản, thường là CV scan: thử đọc bằng OCR.
        # OCR lỗi hay chưa cài cũng không được làm hỏng việc tải CV lên.
        try:
            ocr_text = normalize_text(cv_ocr.ocr_document(document))
        except Exception:
            ocr_text = ""
    finally:
        document.close()

    if not ocr_text:
        return "", STATUS_NO_TEXT

    return ocr_text, STATUS_COMPLETED_OCR
