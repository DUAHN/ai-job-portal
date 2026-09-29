"""Đọc chữ từ CV dạng ảnh (PDF scan, PDF chụp từ điện thoại) bằng OCR.

PyMuPDF chuyển từng trang PDF thành ảnh rồi nhờ Tesseract nhận dạng chữ.
Module chỉ được gọi khi PDF không có lớp văn bản (app/cv_text.py).

Tesseract là chương trình cài riêng trên máy, không cài bằng pip. Mỗi ngôn
ngữ cần một file dữ liệu, ví dụ vie.traineddata cho tiếng Việt. Lưu ý: nếu
thiếu file của một ngôn ngữ, Tesseract không báo lỗi mà lặng lẽ bỏ ngôn ngữ
đó, khiến chữ có dấu bị đọc sai. Vì vậy module tự kiểm tra đủ file của mọi
ngôn ngữ trong OCR_LANGUAGE trước khi dùng; thiếu thì coi như OCR không dùng
được, CV vẫn được lưu với trạng thái no_text như trước.

Module không bao giờ báo lỗi ra ngoài: mọi trục trặc đều trả về chuỗi rỗng.
"""

import os
import threading
from pathlib import Path

import pymupdf

from app import config


# OCR ra ít ký tự hơn mức này (không tính khoảng trắng) thì coi như không đọc
# được gì, tránh lưu vài ký tự rác nhận nhầm từ ảnh chân dung hay logo.
MIN_OCR_CHARACTERS = 20

# Nơi bộ cài Tesseract cho Windows thường đặt thư mục dữ liệu ngôn ngữ.
WINDOWS_TESSDATA_DIRS = (
    Path(r"C:\Program Files\Tesseract-OCR\tessdata"),
    Path(r"C:\Program Files (x86)\Tesseract-OCR\tessdata"),
)

_lock = threading.Lock()
_checked = False
_tessdata_dir: str | None = None


# Danh sách ngôn ngữ cần dùng, ví dụ "vie+eng" thành ["vie", "eng"].
def required_languages() -> list[str]:
    return [
        language.strip()
        for language in config.OCR_LANGUAGE.split("+")
        if language.strip()
    ]


# Thư mục có đủ file dữ liệu cho mọi ngôn ngữ cần dùng hay không.
def has_languages(directory: str | Path | None, languages: list[str]) -> bool:
    if not directory or not languages:
        return False

    folder = Path(directory)

    return all(
        (folder / f"{language}.traineddata").is_file()
        for language in languages
    )


# Các thư mục có thể chứa dữ liệu Tesseract, theo thứ tự ưu tiên:
# cấu hình trong .env, biến TESSDATA_PREFIX, nơi PyMuPDF tự tìm, nơi cài
# mặc định trên Windows.
def candidate_directories() -> list[str]:
    candidates: list[str] = []

    if config.OCR_TESSDATA_DIR:
        candidates.append(config.OCR_TESSDATA_DIR)

    prefix = os.getenv("TESSDATA_PREFIX", "").strip()

    if prefix:
        candidates.append(prefix)

    try:
        found = pymupdf.get_tessdata()

        if found:
            candidates.append(str(found))
    except Exception:
        # PyMuPDF không tìm thấy Tesseract trên máy.
        pass

    candidates.extend(str(path) for path in WINDOWS_TESSDATA_DIRS)

    return candidates


# Thư mục đầu tiên có đủ dữ liệu ngôn ngữ, None nếu không có.
def find_tessdata_dir() -> str | None:
    languages = required_languages()

    for directory in candidate_directories():
        if has_languages(directory, languages):
            return directory

    return None


# Thư mục dữ liệu Tesseract đang dùng. Chỉ tìm một lần cho cả vòng đời
# của tiến trình backend. None nghĩa là OCR không dùng được.
def get_tessdata_dir() -> str | None:
    global _checked, _tessdata_dir

    if _checked:
        return _tessdata_dir

    with _lock:
        if _checked:
            return _tessdata_dir

        _tessdata_dir = find_tessdata_dir() if config.OCR_ENABLED else None
        _checked = True

        return _tessdata_dir


def is_available() -> bool:
    return get_tessdata_dir() is not None


# Xóa kết quả tìm kiếm đã lưu. Dùng trong kiểm thử để đổi cấu hình.
def reset_cache() -> None:
    global _checked, _tessdata_dir

    with _lock:
        _checked = False
        _tessdata_dir = None


# Đọc chữ của các trang đầu trong một PDF đã mở.
# Chỉ đọc tối đa OCR_MAX_PAGES trang để việc tải CV không phải chờ quá lâu.
# Trang nào lỗi thì bỏ qua trang đó. Trả về "" nếu OCR không dùng được hoặc
# không đọc được đủ chữ.
def ocr_document(document) -> str:
    tessdata_dir = get_tessdata_dir()

    if tessdata_dir is None:
        return ""

    page_count = min(document.page_count, max(0, config.OCR_MAX_PAGES))
    page_texts: list[str] = []

    for index in range(page_count):
        try:
            page = document[index]
            textpage = page.get_textpage_ocr(
                language=config.OCR_LANGUAGE,
                dpi=config.OCR_DPI,
                full=True,
                tessdata=tessdata_dir,
            )
            page_texts.append(page.get_text(textpage=textpage))
        except Exception:
            continue

    text = "\n".join(page_texts).strip()

    if len("".join(text.split())) < MIN_OCR_CHARACTERS:
        return ""

    return text
