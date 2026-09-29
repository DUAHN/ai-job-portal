"""Kiểm thử phần đọc CV dạng ảnh bằng OCR.

Phần lớn test thay Tesseract bằng hàm giả nên chạy được trên mọi máy. Các
test cuối cần Tesseract thật và tự bỏ qua nếu máy chưa cài.
Mọi file PDF đều được tạo ngay trong test, không dùng CV thật.
"""

import pymupdf
import pytest

from app import config, cv_ocr
from app.cv_extract import extract_from_text, normalize_for_match
from app.cv_text import (
    STATUS_COMPLETED,
    STATUS_COMPLETED_OCR,
    STATUS_NO_TEXT,
    extract_text_from_pdf,
)
from tests.helpers import (
    build_image_only_pdf_bytes,
    build_pdf_bytes,
    create_candidate,
)


# Bật OCR cho một test và xóa kết quả tìm Tesseract đã lưu.
@pytest.fixture()
def ocr_enabled(monkeypatch):
    monkeypatch.setattr(config, "OCR_ENABLED", True)
    cv_ocr.reset_cache()


# Thay OCR bằng hàm giả trả về đoạn chữ định sẵn, ghi lại số lần được gọi.
def install_fake_ocr(monkeypatch, result):
    calls = []

    def fake_ocr_document(document):
        calls.append(document.page_count)

        if isinstance(result, Exception):
            raise result

        return result

    monkeypatch.setattr(cv_ocr, "ocr_document", fake_ocr_document)

    return calls


# ---- Luồng xử lý trong cv_text, dùng OCR giả ----


def test_pdf_with_text_layer_does_not_use_ocr(monkeypatch):
    calls = install_fake_ocr(monkeypatch, "khong duoc dung")

    text, status = extract_text_from_pdf(build_pdf_bytes("Nguyen Van A"))

    assert status == STATUS_COMPLETED
    assert "Nguyen Van A" in text
    assert calls == []


def test_image_pdf_read_by_ocr_gets_completed_ocr_status(monkeypatch):
    install_fake_ocr(
        monkeypatch,
        "Nguyen Van A   \n\n\n\nBusiness Analyst\nKỹ năng: Python, SQL",
    )

    text, status = extract_text_from_pdf(build_image_only_pdf_bytes())

    assert status == STATUS_COMPLETED_OCR
    # Văn bản OCR cũng được chuẩn hóa giống văn bản đọc trực tiếp.
    assert text == "Nguyen Van A\n\nBusiness Analyst\nKỹ năng: Python, SQL"


def test_image_pdf_stays_no_text_when_ocr_reads_nothing(monkeypatch):
    install_fake_ocr(monkeypatch, "")

    text, status = extract_text_from_pdf(build_image_only_pdf_bytes())

    assert (text, status) == ("", STATUS_NO_TEXT)


def test_ocr_error_does_not_break_pdf_reading(monkeypatch):
    install_fake_ocr(monkeypatch, RuntimeError("Tesseract bi loi"))

    text, status = extract_text_from_pdf(build_image_only_pdf_bytes())

    assert (text, status) == ("", STATUS_NO_TEXT)


def test_ocr_disabled_keeps_no_text_status():
    # conftest.py tắt OCR mặc định, và không có hàm giả nào được cài.
    assert config.OCR_ENABLED is False

    text, status = extract_text_from_pdf(build_image_only_pdf_bytes())

    assert (text, status) == ("", STATUS_NO_TEXT)
    assert cv_ocr.is_available() is False


# ---- Tìm dữ liệu ngôn ngữ của Tesseract ----


def make_tessdata(directory, languages: list[str]):
    directory.mkdir(parents=True, exist_ok=True)

    for language in languages:
        (directory / f"{language}.traineddata").write_bytes(b"du lieu gia")

    return directory


def make_fake_command(directory):
    directory.mkdir(parents=True, exist_ok=True)
    command = directory / "tesseract.exe"
    command.write_bytes(b"")

    return command


def test_required_languages_are_split_by_plus(monkeypatch):
    monkeypatch.setattr(config, "OCR_LANGUAGE", " vie + eng ")

    assert cv_ocr.required_languages() == ["vie", "eng"]


def test_default_language_is_vietnamese():
    assert config.OCR_LANGUAGE == "vie"


def test_missing_language_file_is_detected(tmp_path):
    folder = make_tessdata(tmp_path / "tessdata", ["eng"])

    # Thiếu vie.traineddata thì không được coi là đủ, vì Tesseract sẽ lặng lẽ
    # bỏ tiếng Việt và đọc sai chữ có dấu.
    assert cv_ocr.has_languages(folder, ["vie", "eng"]) is False
    assert cv_ocr.has_languages(folder, ["eng"]) is True
    assert cv_ocr.has_languages(None, ["eng"]) is False
    assert cv_ocr.has_languages(folder, []) is False


def test_configured_paths_are_used(tmp_path, monkeypatch, ocr_enabled):
    folder = make_tessdata(tmp_path / "Tesseract-OCR" / "tessdata", ["vie"])
    command = make_fake_command(tmp_path / "Tesseract-OCR")
    monkeypatch.setattr(config, "OCR_TESSDATA_DIR", str(folder))
    monkeypatch.setattr(config, "OCR_TESSERACT_CMD", str(command))
    monkeypatch.setattr(config, "OCR_LANGUAGE", "vie")

    assert cv_ocr.candidate_directories()[0] == str(folder)
    assert cv_ocr.get_setup() == cv_ocr.OcrSetup(str(command), str(folder))
    assert cv_ocr.is_available() is True


def test_configured_command_that_does_not_exist_is_rejected(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "OCR_TESSERACT_CMD", str(tmp_path / "khong-co.exe"))

    assert cv_ocr.find_tesseract_command() is None


def test_command_is_found_next_to_tessdata(tmp_path, monkeypatch):
    folder = make_tessdata(tmp_path / "Tesseract-OCR" / "tessdata", ["vie"])
    command = make_fake_command(tmp_path / "Tesseract-OCR")
    monkeypatch.setattr(config, "OCR_TESSERACT_CMD", "")
    monkeypatch.setattr(cv_ocr.shutil, "which", lambda name: None)

    assert cv_ocr.find_tesseract_command(str(folder)) == str(command)


def test_ocr_unavailable_without_language_data(monkeypatch, ocr_enabled):
    monkeypatch.setattr(config, "OCR_LANGUAGE", "khong-co-ngon-ngu-nay")

    assert cv_ocr.get_setup() is None
    assert cv_ocr.ocr_document(pymupdf.open()) == ""


def test_ocr_unavailable_without_tesseract_program(tmp_path, monkeypatch, ocr_enabled):
    folder = make_tessdata(tmp_path / "tessdata", ["vie"])
    monkeypatch.setattr(config, "OCR_TESSDATA_DIR", str(folder))
    monkeypatch.setattr(config, "OCR_LANGUAGE", "vie")
    monkeypatch.setattr(cv_ocr, "find_tesseract_command", lambda tessdata_dir=None: None)

    assert cv_ocr.get_setup() is None


def test_setup_search_result_is_cached(tmp_path, monkeypatch, ocr_enabled):
    folder = make_tessdata(tmp_path / "Tesseract-OCR" / "tessdata", ["vie"])
    command = make_fake_command(tmp_path / "Tesseract-OCR")
    monkeypatch.setattr(config, "OCR_TESSDATA_DIR", str(folder))
    monkeypatch.setattr(config, "OCR_TESSERACT_CMD", str(command))
    monkeypatch.setattr(config, "OCR_LANGUAGE", "vie")

    first = cv_ocr.get_setup()

    # Đổi cấu hình sau khi đã tìm thì kết quả cũ vẫn được dùng cho tới khi
    # xóa bộ nhớ đệm.
    monkeypatch.setattr(config, "OCR_LANGUAGE", "khong-co-ngon-ngu-nay")

    assert cv_ocr.get_setup() == first

    cv_ocr.reset_cache()

    assert cv_ocr.get_setup() is None


# ---- Đọc từng trang trong cv_ocr, thay chương trình tesseract bằng hàm giả ----


FAKE_SETUP = cv_ocr.OcrSetup(command="tesseract-gia", tessdata_dir="tessdata-gia")


def install_fake_tesseract(monkeypatch, page_text: str, failing_pages=()):
    calls = []

    def fake_run_tesseract(image, setup):
        page_number = len(calls)
        calls.append(image)

        if page_number in failing_pages:
            raise RuntimeError("Tesseract bi loi o trang nay")

        return f"{page_text} trang-{page_number}"

    monkeypatch.setattr(cv_ocr, "get_setup", lambda: FAKE_SETUP)
    monkeypatch.setattr(cv_ocr, "run_tesseract", fake_run_tesseract)

    return calls


def open_image_pdf(page_count: int):
    content = build_image_only_pdf_bytes(["CV"] * page_count, dpi=30)

    return pymupdf.open(stream=content, filetype="pdf")


def test_ocr_reads_at_most_the_configured_number_of_pages(monkeypatch):
    monkeypatch.setattr(config, "OCR_MAX_PAGES", 5)
    calls = install_fake_tesseract(monkeypatch, "Noi dung CV du dai")

    text = cv_ocr.ocr_document(open_image_pdf(7))

    assert len(calls) == 5
    assert "trang-4" in text
    assert "trang-5" not in text


def test_pages_are_sent_as_png_images(monkeypatch):
    calls = install_fake_tesseract(monkeypatch, "Noi dung CV du dai")

    cv_ocr.ocr_document(open_image_pdf(1))

    assert calls[0].startswith(b"\x89PNG")


def test_ocr_skips_a_failing_page_and_keeps_the_others(monkeypatch):
    install_fake_tesseract(monkeypatch, "Noi dung CV du dai", failing_pages={0})

    text = cv_ocr.ocr_document(open_image_pdf(2))

    assert "trang-0" not in text
    assert "trang-1" in text


def test_ocr_result_that_is_too_short_is_ignored(monkeypatch):
    install_fake_tesseract(monkeypatch, "a")

    # "a trang-0" chỉ có 8 ký tự, dưới ngưỡng MIN_OCR_CHARACTERS.
    assert cv_ocr.ocr_document(open_image_pdf(1)) == ""


def test_tesseract_is_called_with_language_layout_mode_and_tessdata(monkeypatch):
    monkeypatch.setattr(config, "OCR_LANGUAGE", "vie")
    received = {}

    def fake_subprocess_run(arguments, **options):
        received["arguments"] = arguments
        received["options"] = options

        class Result:
            stdout = "Kỹ năng: Python, SQL".encode("utf-8")

        return Result()

    monkeypatch.setattr(cv_ocr.subprocess, "run", fake_subprocess_run)

    text = cv_ocr.run_tesseract(b"anh-png", FAKE_SETUP)

    assert text == "Kỹ năng: Python, SQL"
    assert received["arguments"] == [
        "tesseract-gia", "stdin", "stdout",
        "-l", "vie",
        "--psm", "3",
        "--tessdata-dir", "tessdata-gia",
    ]
    assert received["options"]["input"] == b"anh-png"
    assert received["options"]["check"] is True
    assert received["options"]["timeout"] == cv_ocr.PAGE_TIMEOUT_SECONDS


# ---- Cần Tesseract thật, tự bỏ qua nếu máy chưa cài ----


def tesseract_is_installed(languages: list[str]) -> bool:
    tessdata_dir = cv_ocr.find_tessdata_dir(languages)

    return bool(tessdata_dir and cv_ocr.find_tesseract_command(tessdata_dir))


requires_english = pytest.mark.skipif(
    not tesseract_is_installed(["eng"]),
    reason="Máy chưa cài Tesseract kèm gói tiếng Anh",
)

requires_vietnamese = pytest.mark.skipif(
    not tesseract_is_installed(["vie"]),
    reason="Máy chưa cài Tesseract kèm gói tiếng Việt",
)


@requires_english
def test_real_tesseract_reads_an_image_only_pdf(monkeypatch, ocr_enabled):
    monkeypatch.setattr(config, "OCR_LANGUAGE", "eng")

    text, status = extract_text_from_pdf(build_image_only_pdf_bytes())

    assert status == STATUS_COMPLETED_OCR
    assert "Business Analyst" in text
    assert "Python" in text


@requires_english
def test_uploading_a_scanned_cv_gives_extracted_skills(
    client,
    monkeypatch,
    ocr_enabled,
):
    monkeypatch.setattr(config, "OCR_LANGUAGE", "eng")
    headers = create_candidate(client, "cvscan@example.com")

    response = client.post(
        "/candidate/cv",
        files={
            "file": ("cv-scan.pdf", build_image_only_pdf_bytes(), "application/pdf"),
        },
        headers=headers,
    )

    assert response.status_code == 201, response.text
    assert response.json()["processing_status"] == STATUS_COMPLETED_OCR

    detail = client.get("/candidate/cv", headers=headers).json()
    extraction = client.get("/candidate/cv/extraction", headers=headers).json()

    assert "Business Analyst" in detail["extracted_text"]
    assert {"Python", "SQL", "Excel"} <= set(extraction["skills"])


VIETNAMESE_CV = """TRẦN THỊ BÌNH
Kế toán tổng hợp

MỤC TIÊU NGHỀ NGHIỆP
Phát triển lên vị trí kế toán trưởng trong doanh nghiệp sản xuất.

KỸ NĂNG
MISA, Excel, báo cáo thuế, quyết toán thuế
"""


# Lỗi từng gặp: hàm OCR của PyMuPDF làm dính các từ tiếng Việt có dấu
# ("KẾTOÁN", "NGHỀNGHIỆP"), khiến mục kỹ năng không được nhận ra.
@requires_vietnamese
def test_vietnamese_words_are_not_glued_together(monkeypatch, ocr_enabled):
    import numpy as np

    from ml import evaluate_ocr

    if evaluate_ocr.find_font() is None:
        pytest.skip("Máy không có font tiếng Việt để vẽ CV mẫu")

    monkeypatch.setattr(config, "OCR_LANGUAGE", "vie")
    source, _drawn = evaluate_ocr.text_to_pdf(VIETNAMESE_CV, max_pages=1)
    image_pdf = evaluate_ocr.build_image_pdf(
        source,
        evaluate_ocr.CONDITIONS["ro-net"],
        np.random.default_rng(0),
        1,
    )

    text, status = extract_text_from_pdf(image_pdf.tobytes())
    skills = extract_from_text(text)["skills"]

    # So ở dạng bỏ dấu: test này chỉ kiểm tra dấu cách giữa các từ. OCR vẫn có
    # thể đọc sai một dấu tùy font và máy (ví dụ "NGHỀ" thành "NGHÈ").
    plain = normalize_for_match(text)

    assert status == STATUS_COMPLETED_OCR
    assert "ky nang" in plain
    assert "muc tieu nghe nghiep" in plain
    assert "ke toan tong hop" in plain
    assert "ketoan" not in plain
    assert "báo cáo thuế" in skills
    assert "quyết toán thuế" in skills