"""Đọc chữ từ CV dạng ảnh (PDF scan, PDF chụp từ điện thoại) bằng OCR.

PyMuPDF chuyển từng trang PDF thành ảnh, rồi chương trình Tesseract nhận dạng
chữ trong ảnh. Module chỉ được gọi khi PDF không có lớp văn bản
(app/cv_text.py).

Vì sao gọi thẳng chương trình tesseract thay vì hàm OCR có sẵn của PyMuPDF:
PyMuPDF tự dựng lại dấu cách từ khoảng hở giữa các ký tự, mà chữ tiếng Việt
có dấu chồng làm khoảng hở hẹp lại, nên nhiều từ bị dính nhau ("KẾTOÁN",
"NGHỀNGHIỆP"). Tiêu đề mục như "KỸ NĂNG" không còn nhận ra được và phần trích
xuất bỏ sót gần hết kỹ năng. Kết quả của chính Tesseract giữ đúng dấu cách.

Tesseract là chương trình cài riêng trên máy, không cài bằng pip. Mỗi ngôn
ngữ cần một file dữ liệu, ví dụ vie.traineddata cho tiếng Việt. Nếu thiếu file
của một ngôn ngữ, module coi như OCR không dùng được thay vì để Tesseract đọc
sai dấu. Khi đó CV vẫn được lưu với trạng thái no_text như trước.

Module không bao giờ báo lỗi ra ngoài: mọi trục trặc đều trả về chuỗi rỗng.
"""

import os
import shutil
import subprocess
import threading
from dataclasses import dataclass
from pathlib import Path

import pymupdf

from app import config


# OCR ra ít ký tự hơn mức này (không tính khoảng trắng) thì coi như không đọc
# được gì, tránh lưu vài ký tự rác nhận nhầm từ ảnh chân dung hay logo.
MIN_OCR_CHARACTERS = 20

# Chế độ phân tích bố cục của Tesseract: 3 là tự động, đọc được cả trang hơi
# nghiêng và giữ nguyên các dòng có dấu "|". Chế độ 6 (coi cả trang là một
# khối) đọc sai nhiều khi ảnh bị nghiêng.
PAGE_SEGMENTATION_MODE = "3"

# Thời gian tối đa cho một trang, quá thì bỏ qua trang đó.
PAGE_TIMEOUT_SECONDS = 60

# Nơi bộ cài Tesseract cho Windows thường đặt chương trình.
WINDOWS_INSTALL_DIRS = (
    Path(r"C:\Program Files\Tesseract-OCR"),
    Path(r"C:\Program Files (x86)\Tesseract-OCR"),
)


@dataclass(frozen=True)
class OcrSetup:
    command: str
    tessdata_dir: str


_lock = threading.Lock()
_checked = False
_setup: OcrSetup | None = None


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

    candidates.extend(str(path / "tessdata") for path in WINDOWS_INSTALL_DIRS)

    return candidates


# Thư mục đầu tiên có đủ dữ liệu ngôn ngữ, None nếu không có.
def find_tessdata_dir(languages: list[str] | None = None) -> str | None:
    wanted = languages if languages is not None else required_languages()

    for directory in candidate_directories():
        if has_languages(directory, wanted):
            return directory

    return None


# Đường dẫn chương trình tesseract, None nếu không tìm thấy.
# Thứ tự: cấu hình trong .env, PATH của hệ thống, cạnh thư mục tessdata,
# nơi cài mặc định trên Windows.
def find_tesseract_command(tessdata_dir: str | None = None) -> str | None:
    if config.OCR_TESSERACT_CMD:
        return config.OCR_TESSERACT_CMD if Path(config.OCR_TESSERACT_CMD).is_file() else None

    found = shutil.which("tesseract")

    if found:
        return found

    folders = [Path(tessdata_dir).parent] if tessdata_dir else []
    folders.extend(WINDOWS_INSTALL_DIRS)

    for folder in folders:
        for name in ("tesseract.exe", "tesseract"):
            path = folder / name

            if path.is_file():
                return str(path)

    return None


# Chương trình và dữ liệu Tesseract đang dùng. Chỉ tìm một lần cho cả vòng
# đời của tiến trình backend. None nghĩa là OCR không dùng được.
def get_setup() -> OcrSetup | None:
    global _checked, _setup

    if _checked:
        return _setup

    with _lock:
        if _checked:
            return _setup

        _setup = None

        if config.OCR_ENABLED:
            tessdata_dir = find_tessdata_dir()
            command = find_tesseract_command(tessdata_dir) if tessdata_dir else None

            if tessdata_dir and command:
                _setup = OcrSetup(command=command, tessdata_dir=tessdata_dir)

        _checked = True

        return _setup


def is_available() -> bool:
    return get_setup() is not None


# Xóa kết quả tìm kiếm đã lưu. Dùng trong kiểm thử để đổi cấu hình.
def reset_cache() -> None:
    global _checked, _setup

    with _lock:
        _checked = False
        _setup = None


# Chuyển một trang PDF thành ảnh PNG đen trắng ở độ phân giải OCR_DPI.
def render_page(page) -> bytes:
    pixmap = page.get_pixmap(dpi=config.OCR_DPI, colorspace=pymupdf.csGRAY)

    return pixmap.tobytes("png")


# Gửi một ảnh cho tesseract qua stdin và đọc chữ từ stdout.
def run_tesseract(image: bytes, setup: OcrSetup) -> str:
    result = subprocess.run(
        [
            setup.command,
            "stdin",
            "stdout",
            "-l",
            config.OCR_LANGUAGE,
            "--psm",
            PAGE_SEGMENTATION_MODE,
            "--tessdata-dir",
            setup.tessdata_dir,
        ],
        input=image,
        capture_output=True,
        timeout=PAGE_TIMEOUT_SECONDS,
        check=True,
    )

    return result.stdout.decode("utf-8", errors="replace")


# Đọc chữ của các trang đầu trong một PDF đã mở.
# Chỉ đọc tối đa OCR_MAX_PAGES trang để việc tải CV không phải chờ quá lâu.
# Trang nào lỗi thì bỏ qua trang đó. Trả về "" nếu OCR không dùng được hoặc
# không đọc được đủ chữ.
def ocr_document(document) -> str:
    setup = get_setup()

    if setup is None:
        return ""

    page_count = min(document.page_count, max(0, config.OCR_MAX_PAGES))
    page_texts: list[str] = []

    for index in range(page_count):
        try:
            page_texts.append(run_tesseract(render_page(document[index]), setup))
        except Exception:
            continue

    text = "\n".join(page_texts).strip()

    if len("".join(text.split())) < MIN_OCR_CHARACTERS:
        return ""

    return text
