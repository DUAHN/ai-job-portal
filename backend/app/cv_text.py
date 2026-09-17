"""Đọc nội dung văn bản từ file PDF bằng PyMuPDF.

Module này chỉ làm việc với dữ liệu trong bộ nhớ và không bao giờ báo lỗi
ra ngoài: mọi trường hợp PDF bất thường đều được quy về một trạng thái
xử lý để lưu vào cột processing_status của bảng cvs.
"""

import re

import pymupdf


# Các trạng thái xử lý một file CV.
STATUS_PENDING = "pending"
STATUS_COMPLETED = "completed"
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
#   completed  đọc được văn bản
#   no_text    PDF mở được nhưng không có chữ, ví dụ CV dạng ảnh scan
#   encrypted  PDF có mật khẩu
#   failed     file hỏng hoặc không phải PDF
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
    finally:
        document.close()

    text = normalize_text("\n".join(page_texts))

    if not text:
        return "", STATUS_NO_TEXT

    return text, STATUS_COMPLETED
