"""Kiểm thử phần đọc CV dạng ảnh bằng OCR.

Phần lớn test thay Tesseract bằng hàm giả nên chạy được trên mọi máy. Các
test cuối cần Tesseract thật (gói tiếng Anh) và tự bỏ qua nếu máy chưa cài.
Mọi file PDF đều được tạo ngay trong test, không dùng CV thật.
"""

import pymupdf
import pytest

from app import config, cv_ocr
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


def test_required_languages_are_split_by_plus(monkeypatch):
    monkeypatch.setattr(config, "OCR_LANGUAGE", " vie + eng ")

    assert cv_ocr.required_languages() == ["vie", "eng"]


def test_missing_language_file_is_detected(tmp_path):
    folder = make_tessdata(tmp_path / "tessdata", ["eng"])

    # Thiếu vie.traineddata thì không được coi là đủ, vì Tesseract sẽ lặng lẽ
    # bỏ tiếng Việt và đọc sai chữ có dấu.
    assert cv_ocr.has_languages(folder, ["vie", "eng"]) is False
    assert cv_ocr.has_languages(folder, ["eng"]) is True
    assert cv_ocr.has_languages(None, ["eng"]) is False
    assert cv_ocr.has_languages(folder, []) is False


def test_configured_tessdata_dir_is_used_first(tmp_path, monkeypatch, ocr_enabled):
    folder = make_tessdata(tmp_path / "tessdata", ["vie", "eng"])
    monkeypatch.setattr(config, "OCR_TESSDATA_DIR", str(folder))
    monkeypatch.setattr(config, "OCR_LANGUAGE", "vie+eng")

    assert cv_ocr.candidate_directories()[0] == str(folder)
    assert cv_ocr.get_tessdata_dir() == str(folder)
    assert cv_ocr.is_available() is True


def test_ocr_unavailable_when_no_directory_has_the_languages(
    monkeypatch,
    ocr_enabled,
):
    monkeypatch.setattr(config, "OCR_LANGUAGE", "khong-co-ngon-ngu-nay")

    assert cv_ocr.get_tessdata_dir() is None
    assert cv_ocr.ocr_document(pymupdf.open()) == ""


def test_tessdata_search_result_is_cached(tmp_path, monkeypatch, ocr_enabled):
    folder = make_tessdata(tmp_path / "tessdata", ["eng"])
    monkeypatch.setattr(config, "OCR_TESSDATA_DIR", str(folder))
    monkeypatch.setattr(config, "OCR_LANGUAGE", "eng")

    assert cv_ocr.get_tessdata_dir() == str(folder)

    # Đổi cấu hình sau khi đã tìm thì kết quả cũ vẫn được dùng cho tới khi
    # xóa bộ nhớ đệm.
    monkeypatch.setattr(config, "OCR_TESSDATA_DIR", "")
    monkeypatch.setattr(config, "OCR_LANGUAGE", "khong-co-ngon-ngu-nay")

    assert cv_ocr.get_tessdata_dir() == str(folder)

    cv_ocr.reset_cache()

    assert cv_ocr.get_tessdata_dir() is None


# ---- Đọc từng trang trong cv_ocr, thay Tesseract bằng hàm giả ----


def install_fake_tesseract(monkeypatch, page_text: str, failing_pages=()):
    pages_read = []

    def fake_get_textpage_ocr(page, **options):
        pages_read.append(page.number)

        if page.number in failing_pages:
            raise RuntimeError("Tesseract bi loi o trang nay")

        return f"trang-{page.number}"

    def fake_get_text(page, *args, textpage=None, **kwargs):
        return f"{page_text} {textpage}"

    monkeypatch.setattr(cv_ocr, "get_tessdata_dir", lambda: "tessdata-gia")
    monkeypatch.setattr(pymupdf.Page, "get_textpage_ocr", fake_get_textpage_ocr)
    monkeypatch.setattr(pymupdf.Page, "get_text", fake_get_text)

    return pages_read


def open_image_pdf(page_count: int):
    content = build_image_only_pdf_bytes(["CV"] * page_count, dpi=30)

    return pymupdf.open(stream=content, filetype="pdf")


def test_ocr_reads_at_most_the_configured_number_of_pages(monkeypatch):
    monkeypatch.setattr(config, "OCR_MAX_PAGES", 5)
    pages_read = install_fake_tesseract(monkeypatch, "Noi dung CV du dai")
    document = open_image_pdf(7)

    text = cv_ocr.ocr_document(document)

    assert pages_read == [0, 1, 2, 3, 4]
    assert "trang-4" in text
    assert "trang-5" not in text


def test_ocr_skips_a_failing_page_and_keeps_the_others(monkeypatch):
    pages_read = install_fake_tesseract(
        monkeypatch,
        "Noi dung CV du dai",
        failing_pages={0},
    )
    document = open_image_pdf(2)

    text = cv_ocr.ocr_document(document)

    assert pages_read == [0, 1]
    assert "trang-0" not in text
    assert "trang-1" in text


def test_ocr_result_that_is_too_short_is_ignored(monkeypatch):
    install_fake_tesseract(monkeypatch, "a")
    document = open_image_pdf(1)

    # "a trang-0" chỉ có 8 ký tự, dưới ngưỡng MIN_OCR_CHARACTERS.
    assert cv_ocr.ocr_document(document) == ""


def test_ocr_passes_language_dpi_and_tessdata_to_tesseract(monkeypatch):
    monkeypatch.setattr(config, "OCR_LANGUAGE", "vie+eng")
    monkeypatch.setattr(config, "OCR_DPI", 250)
    received = {}

    def fake_get_textpage_ocr(page, **options):
        received.update(options)

        return None

    monkeypatch.setattr(cv_ocr, "get_tessdata_dir", lambda: "tessdata-gia")
    monkeypatch.setattr(pymupdf.Page, "get_textpage_ocr", fake_get_textpage_ocr)
    monkeypatch.setattr(
        pymupdf.Page,
        "get_text",
        lambda page, *args, **kwargs: "Noi dung CV du dai de nhan",
    )

    cv_ocr.ocr_document(open_image_pdf(1))

    assert received == {
        "language": "vie+eng",
        "dpi": 250,
        "full": True,
        "tessdata": "tessdata-gia",
    }


# ---- Cần Tesseract thật, tự bỏ qua nếu máy chưa cài ----


def tesseract_with_english_is_installed() -> bool:
    return any(
        cv_ocr.has_languages(directory, ["eng"])
        for directory in cv_ocr.candidate_directories()
    )


requires_tesseract = pytest.mark.skipif(
    not tesseract_with_english_is_installed(),
    reason="Máy chưa cài Tesseract kèm gói tiếng Anh",
)


@requires_tesseract
def test_real_tesseract_reads_an_image_only_pdf(monkeypatch, ocr_enabled):
    # Dùng gói tiếng Anh để test chạy được cả trên máy chưa có gói tiếng Việt.
    monkeypatch.setattr(config, "OCR_LANGUAGE", "eng")

    text, status = extract_text_from_pdf(build_image_only_pdf_bytes())

    assert status == STATUS_COMPLETED_OCR
    assert "Business Analyst" in text
    assert "Python" in text


@requires_tesseract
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

