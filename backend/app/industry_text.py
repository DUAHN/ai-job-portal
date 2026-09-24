"""Làm sạch văn bản CV trước khi đưa vào mô hình phân loại nhóm ngành.

Cùng một hàm được dùng ở cả ba nơi: chuẩn bị dữ liệu, huấn luyện và dự
đoán. Nhờ vậy văn bản lúc dự đoán được xử lý giống hệt lúc huấn luyện.

Hàm cũng bỏ email, đường link và số điện thoại. Các thông tin này không
giúp gì cho việc đoán ngành, lại là dữ liệu cá nhân.
"""

import re
import unicodedata


# Văn bản dài hơn mức này được cắt bớt, phần đuôi hầu như không đổi kết quả.
MAX_CLASSIFIER_TEXT_LENGTH = 20_000

EMAIL_PATTERN = re.compile(r"\S+@\S+\.\S+")
URL_PATTERN = re.compile(r"(https?://|www\.)\S+", re.IGNORECASE)

# Số điện thoại dạng 0912 345 678, +84 912.345.678 hoặc (555) 123-4567.
# Mỗi nhóm số chỉ cách nhau tối đa một ký tự, nên khoảng năm như
# "2018 - 2020" không bị nhận nhầm.
PHONE_PATTERN = re.compile(
    r"(?<!\w)(?:\+\d{1,3}[\s.-]?)?\(?\d{3,4}\)?[\s.-]?\d{3}[\s.-]?\d{3,4}(?!\w)"
)

# Ký tự điều khiển và ký tự lạ thường gặp khi đọc PDF.
CONTROL_PATTERN = re.compile(r"[\x00-\x08\x0b-\x1f\x7f​﻿]")

WHITESPACE_PATTERN = re.compile(r"\s+")


# Làm sạch một văn bản CV. Luôn trả về chuỗi, văn bản rỗng trả về "".
def clean_classifier_text(text: str | None) -> str:
    if not text:
        return ""

    cleaned = unicodedata.normalize("NFC", text)
    cleaned = CONTROL_PATTERN.sub(" ", cleaned)
    cleaned = EMAIL_PATTERN.sub(" ", cleaned)
    cleaned = URL_PATTERN.sub(" ", cleaned)
    cleaned = PHONE_PATTERN.sub(" ", cleaned)
    cleaned = WHITESPACE_PATTERN.sub(" ", cleaned).strip()

    return cleaned[:MAX_CLASSIFIER_TEXT_LENGTH]


# Số từ của văn bản đã làm sạch, dùng để loại CV quá ngắn.
def count_words(text: str) -> int:
    return len(text.split())
