"""Kiểm thử script đánh giá OCR (ml/evaluate_ocr.py).

Không dùng CV thật và không cần Tesseract: OCR được thay bằng hàm giả, dữ liệu
được ghi vào thư mục tạm của pytest.
"""

import itertools
import random

import numpy as np
import pymupdf
import pytest

from app import config, cv_ocr
from ml import evaluate_ocr as ocr_eval
from tests.helpers import build_image_only_pdf_bytes, build_pdf_bytes


SAMPLE_CV = """NGUYỄN VĂN A
Business Analyst

KỸ NĂNG
Python, SQL, Excel, Power BI, Jira

KINH NGHIỆM LÀM VIỆC
Công ty TNHH ABC | Thực tập sinh Business Analyst | 06/2025 - 09/2025
Viết user story, vẽ sơ đồ BPMN.
"""


# Levenshtein viết theo cách thông thường, dùng để đối chiếu.
def slow_levenshtein(first, second) -> int:
    previous = list(range(len(second) + 1))

    for i, a in enumerate(first, start=1):
        current = [i]

        for j, b in enumerate(second, start=1):
            current.append(min(
                previous[j] + 1,
                current[j - 1] + 1,
                previous[j - 1] + (a != b),
            ))

        previous = current

    return previous[-1]


# ---- Chỉ số ----


def test_levenshtein_matches_the_textbook_algorithm():
    generator = random.Random(7)

    for _ in range(200):
        first = "".join(generator.choice("abcđ ") for _ in range(generator.randint(0, 12)))
        second = "".join(generator.choice("abcđ ") for _ in range(generator.randint(0, 12)))

        assert ocr_eval.levenshtein(first, second) == slow_levenshtein(first, second)


def test_levenshtein_known_cases():
    assert ocr_eval.levenshtein("kitten", "sitting") == 3
    assert ocr_eval.levenshtein("", "abc") == 3
    assert ocr_eval.levenshtein("abc", "") == 3
    assert ocr_eval.levenshtein("giống", "giống") == 0
    assert ocr_eval.levenshtein(["Học", "vấn"], ["Hoc", "vấn"]) == 1


def test_character_error_rate_ignores_extra_whitespace():
    assert ocr_eval.character_error_rate("Học  vấn\n\nĐại học", "Học vấn Đại học") == 0.0


def test_nbsp_and_soft_hyphen_from_pdf_text_are_not_errors():
    reference = "Business\xa0Analyst\xa0|\xa006/2025\xa0\xad\xa009/2025"

    assert ocr_eval.character_error_rate(reference, "Business Analyst | 06/2025 - 09/2025") == 0.0


def test_accent_errors_only_count_in_normal_cer():
    reference = "Kinh nghiệm làm việc"
    hypothesis = "Kinh nghiem lam viec"

    assert ocr_eval.character_error_rate(reference, hypothesis) > 0
    assert ocr_eval.accentless_error_rate(reference, hypothesis) == 0.0


def test_word_error_rate_counts_words():
    assert ocr_eval.word_error_rate("Nguyen Van A", "Nguyen VanA") == pytest.approx(2 / 3)


def test_error_rate_with_empty_texts():
    assert ocr_eval.character_error_rate("", "") == 0.0
    assert ocr_eval.character_error_rate("", "rac") == 1.0
    assert ocr_eval.character_error_rate("abc", "") == 1.0


def test_compare_skills_counts_kept_and_extra_skills():
    hypothesis = SAMPLE_CV.replace("Power BI, ", "").replace("Jira", "Jira, Docker")

    kept, total, extra = ocr_eval.compare_skills(SAMPLE_CV, hypothesis)

    assert total >= 5
    assert kept == pytest.approx((total - 1) / total)
    assert extra == 1


def test_compare_skills_without_reference_skills():
    assert ocr_eval.compare_skills("Không có gì", "Python") == (None, 0, 1)


# ---- Tạo PDF chỉ có ảnh ----


def test_text_is_drawn_to_pdf_with_readable_text_layer():
    document, drawn = ocr_eval.text_to_pdf(SAMPLE_CV, max_pages=5)

    # Tùy font, PyMuPDF có thể trả dấu cách thành ký tự cách không ngắt
    # (\xa0), ví dụ với Arial trên Windows, nên gộp khoảng trắng trước khi so.
    page_text = " ".join(document[0].get_text().split())

    assert document.page_count == 1
    assert "KỸ NĂNG" in page_text
    assert "Power BI" in drawn


def test_long_text_is_cut_to_the_page_limit():
    text = "\n".join(f"Dòng số {number}" for number in range(400))

    document, drawn = ocr_eval.text_to_pdf(text, max_pages=2)

    assert document.page_count == 2
    assert "Dòng số 0" in drawn
    assert "Dòng số 399" not in drawn


def test_long_line_is_wrapped():
    font = pymupdf.Font("helv")
    lines = ocr_eval.wrap_line("từ " * 200, font, 300)

    assert len(lines) > 1
    assert all(font.text_length(line, fontsize=ocr_eval.FONT_SIZE) <= 300 for line in lines)


@pytest.mark.parametrize("name", list(ocr_eval.CONDITIONS))
def test_image_pdf_has_no_text_layer(name):
    source = pymupdf.open(stream=build_pdf_bytes("Nguyen Van A"), filetype="pdf")
    rng = np.random.default_rng(0)

    image_pdf = ocr_eval.build_image_pdf(source, ocr_eval.CONDITIONS[name], rng, 5)

    assert image_pdf.page_count == 1
    assert image_pdf[0].get_text().strip() == ""
    assert len(image_pdf[0].get_images()) == 1


def test_scan_condition_is_repeatable():
    source = pymupdf.open(stream=build_pdf_bytes("Nguyen Van A"), filetype="pdf")
    condition = ocr_eval.CONDITIONS["scan"]

    first = ocr_eval.render_page(source[0], condition, np.random.default_rng(1))
    second = ocr_eval.render_page(source[0], condition, np.random.default_rng(1))

    assert first == second


# ---- Đọc tập CV ----


def write_dataset(tmp_path):
    cv_dir = tmp_path / "cvs"
    cv_dir.mkdir()
    (cv_dir / "Nguyen Van A.txt").write_text(SAMPLE_CV, encoding="utf-8")
    (cv_dir / "cv-pdf.pdf").write_bytes(build_pdf_bytes("Nguyen Van B\nBusiness Analyst\nSQL, Excel"))
    (cv_dir / "cv-scan.pdf").write_bytes(build_image_only_pdf_bytes())
    labels = tmp_path / "labels.csv"
    labels.write_text(
        "file,label\n"
        "Nguyen Van A.txt,INFORMATION-TECHNOLOGY\n"
        "cv-pdf.pdf,HUMAN-RESOURCES\n"
        "cv-scan.pdf,HUMAN-RESOURCES\n"
        "khong-co.pdf,HUMAN-RESOURCES\n",
        encoding="utf-8",
    )

    return cv_dir, labels


def test_list_cv_files_uses_codes_instead_of_file_names(tmp_path):
    cv_dir, labels = write_dataset(tmp_path)

    files, problems = ocr_eval.list_cv_files(cv_dir, labels)

    assert [code for code, _path in files] == ["vi-001", "vi-002", "vi-003"]
    assert any("khong-co.pdf" in problem for problem in problems)


def test_pdf_without_text_layer_cannot_be_a_reference(tmp_path):
    cv_dir, _labels = write_dataset(tmp_path)

    assert ocr_eval.load_source(cv_dir / "cv-scan.pdf", 5) is None


# ---- Chạy đánh giá với OCR giả ----


def use_temporary_output(monkeypatch, tmp_path, cv_dir, labels):
    monkeypatch.setattr(ocr_eval, "VI_CV_DIR", cv_dir)
    monkeypatch.setattr(ocr_eval, "VI_LABELS_FILE", labels)
    monkeypatch.setattr(ocr_eval, "OUTPUT_DIR", tmp_path / "out")
    monkeypatch.setattr(ocr_eval, "RESULTS_PATH", tmp_path / "out" / "results.json")
    monkeypatch.setattr(ocr_eval, "IMAGES_DIR", tmp_path / "out" / "images")
    monkeypatch.setattr(ocr_eval, "REPORT_PATH", tmp_path / "ocr-results.md")


def test_evaluation_with_perfect_ocr_gives_zero_errors(tmp_path, monkeypatch):
    cv_dir, labels = write_dataset(tmp_path)
    files, _problems = ocr_eval.list_cv_files(cv_dir, labels)
    references = {}

    # OCR giả "đọc" đúng nguyên văn: trả lại văn bản gốc của CV đang xét.
    def perfect_ocr(document):
        return references["current"]

    original_load = ocr_eval.load_source

    def remember_reference(path, max_pages):
        loaded = original_load(path, max_pages)

        if loaded is not None:
            references["current"] = loaded[1]

        return loaded

    monkeypatch.setattr(ocr_eval, "load_source", remember_reference)
    monkeypatch.setattr(cv_ocr, "ocr_document", perfect_ocr)

    rows, skipped = ocr_eval.evaluate(files, log=lambda _message: None)

    assert skipped == ["vi-003"]
    assert len(rows) == 2 * len(ocr_eval.CONDITIONS)
    assert all(row["cer"] == 0 and row["wer"] == 0 for row in rows)
    assert all(row["skills_kept"] == 1.0 for row in rows)

    summary = ocr_eval.summarize(rows)

    assert summary["scan"]["cer_mean"] == 0
    assert summary["ro-net"]["read"] == 2


def test_main_writes_report_without_cv_content(tmp_path, monkeypatch):
    cv_dir, labels = write_dataset(tmp_path)
    use_temporary_output(monkeypatch, tmp_path, cv_dir, labels)
    monkeypatch.setattr(cv_ocr, "is_available", lambda: True)
    monkeypatch.setattr(
        cv_ocr,
        "ocr_document",
        lambda document: "Nguyen Van A Business Analyst Python SQL Excel",
    )

    assert ocr_eval.main([]) == 0

    report = (tmp_path / "ocr-results.md").read_text(encoding="utf-8")

    assert "## Kết quả tổng hợp" in report
    assert "vi-001" in report
    # Không lộ tên file hay nội dung CV.
    assert "Nguyen Van" not in report
    assert "Business Analyst" not in report
    assert (tmp_path / "out" / "results.json").is_file()


def test_main_saves_image_pdfs_when_asked(tmp_path, monkeypatch):
    cv_dir, labels = write_dataset(tmp_path)
    use_temporary_output(monkeypatch, tmp_path, cv_dir, labels)
    monkeypatch.setattr(cv_ocr, "is_available", lambda: True)
    monkeypatch.setattr(cv_ocr, "ocr_document", lambda document: "")

    assert ocr_eval.main(["--limit", "1", "--save-images"]) == 0

    saved = sorted(path.name for path in (tmp_path / "out" / "images").iterdir())

    assert saved == [f"vi-001-{name}.pdf" for name in sorted(ocr_eval.CONDITIONS)]


def test_main_stops_when_ocr_is_unavailable(tmp_path, monkeypatch, capsys):
    cv_dir, labels = write_dataset(tmp_path)
    use_temporary_output(monkeypatch, tmp_path, cv_dir, labels)

    # conftest.py tắt OCR nên OCR không dùng được.
    assert config.OCR_ENABLED is False
    assert ocr_eval.main([]) == 1
    assert "OCR chưa dùng được" in capsys.readouterr().out
    assert not (tmp_path / "ocr-results.md").exists()


def test_main_stops_when_labels_file_is_missing(tmp_path, monkeypatch):
    use_temporary_output(monkeypatch, tmp_path, tmp_path / "cvs", tmp_path / "khong-co.csv")
    monkeypatch.setattr(cv_ocr, "is_available", lambda: True)

    assert ocr_eval.main([]) == 1


def test_conditions_are_all_listed_in_the_report():
    rows = [
        {
            "id": "vi-001", "condition": name, "pages": 1, "reference_chars": 10,
            "cer": 0.1, "cer_accentless": 0.05, "wer": 0.2, "skills_kept": None,
            "reference_skills": 0, "extra_skills": 0, "seconds_per_page": 1.0, "read": True,
        }
        for name in ocr_eval.CONDITIONS
    ]

    report = ocr_eval.build_report(ocr_eval.build_meta(1), rows, [])

    for condition in ocr_eval.CONDITIONS.values():
        assert condition["label"] in report

    # CV không có kỹ năng gốc thì hiện dấu gạch thay vì 0%.
    assert "| — |" in report


def test_levenshtein_handles_every_pair_of_short_words():
    words = ["", "a", "ab", "ba", "abc", "đa"]

    for first, second in itertools.product(words, repeat=2):
        assert ocr_eval.levenshtein(first, second) == slow_levenshtein(first, second)
