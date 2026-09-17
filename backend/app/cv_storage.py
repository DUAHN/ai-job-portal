"""Kiểm tra và lưu file CV do ứng viên tải lên.

Mọi thao tác với file trên ổ đĩa đều đi qua module này, để router chỉ lo
phần quyền và dữ liệu.
"""

import uuid
from pathlib import Path

from app import config


# Tên file dùng khi không đọc được tên gốc do người dùng gửi lên.
DEFAULT_ORIGINAL_FILENAME = "cv.pdf"

# Năm byte đầu của một file PDF hợp lệ.
PDF_MAGIC_BYTES = b"%PDF-"


# Lấy phần mở rộng đã đưa về chữ thường, ví dụ ".pdf".
def get_file_extension(filename: str | None) -> str:
    if not filename:
        return ""

    return Path(filename).suffix.lower()


# Chỉ chấp nhận phần mở rộng nằm trong danh sách cho phép.
def is_allowed_extension(filename: str | None) -> bool:
    return get_file_extension(filename) in config.CV_ALLOWED_EXTENSIONS


# Trình duyệt có thể gửi kèm charset nên phải cắt phần sau dấu chấm phẩy.
def is_allowed_content_type(content_type: str | None) -> bool:
    if not content_type:
        return False

    main_type = content_type.split(";")[0].strip().lower()

    return main_type in config.CV_ALLOWED_CONTENT_TYPES


# File rỗng và file vượt dung lượng đều bị từ chối.
def is_allowed_size(size: int) -> bool:
    return 0 < size <= config.CV_MAX_SIZE_BYTES


# Kiểm tra nội dung thật sự là PDF, chống trường hợp đổi tên đuôi file.
def looks_like_pdf(content: bytes) -> bool:
    return content.startswith(PDF_MAGIC_BYTES)


# Chỉ giữ lại tên file để hiển thị, bỏ mọi đường dẫn người dùng gửi lên.
def clean_original_filename(filename: str | None) -> str:
    if not filename:
        return DEFAULT_ORIGINAL_FILENAME

    plain_name = Path(filename.replace("\\", "/")).name.strip()

    if not plain_name or plain_name in {".", ".."}:
        return DEFAULT_ORIGINAL_FILENAME

    return plain_name[:255]


# Tên file lưu trên đĩa được sinh ngẫu nhiên, không lấy từ tên người dùng gửi.
def build_stored_filename(extension: str = ".pdf") -> str:
    return f"{uuid.uuid4().hex}{extension}"


# Ghi nội dung file xuống thư mục upload và trả về đường dẫn đã lưu.
def save_cv_file(content: bytes, extension: str = ".pdf") -> str:
    config.CV_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    file_path = config.CV_UPLOAD_DIR / build_stored_filename(extension)
    file_path.write_bytes(content)

    return str(file_path)


# Đọc lại nội dung file đã lưu; trả về None nếu file không còn trên đĩa.
def read_cv_file(file_path: str) -> bytes | None:
    path = Path(file_path)

    if not path.is_file():
        return None

    return path.read_bytes()


# Xóa file khỏi đĩa. Bỏ qua nếu file đã không còn.
def delete_cv_file(file_path: str) -> None:
    try:
        Path(file_path).unlink(missing_ok=True)
    except OSError:
        pass
