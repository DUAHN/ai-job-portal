"""Kiểm thử script đánh giá lời giải thích, dùng LLM giả.

Dữ liệu đánh giá là các ca tổng hợp, không có CV thật.
"""

import json
import unicodedata

import pytest

from app import llm_client
from app.skill_dictionary import SKILL_ALIASES
from ml import evaluate_explanations as ev
from ml.explanation_checks import (
    check_explanation,
    count_sentences,
    find_score_numbers,
    find_unsupported_skills,
    has_personal_data,
    is_vietnamese,
)


CASE = {
    "id": "T01",
    "situation": "Ca thử",
    "overall_score": 72.4,
    "semantic_score": 70.0,
    "skill_score": 75.6,
    "matched_skills": ["Python", "SQL"],
    "missing_skills": ["Docker"],
    "personal_values": ["Trần Thị Bích Ngọc", "0987654321"],
}

GOOD_TEXT = (
    "CV của bạn đạt 72/100 điểm vì đã có Python và SQL. "
    "Nội dung kinh nghiệm khá gần với mô tả công việc. "
    "Bạn nên bổ sung Docker để tăng mức phù hợp."
)


def fake_generator(_system: str, _user: str) -> str:
    return GOOD_TEXT


def no_sleep(_seconds: float) -> None:
    return None


def test_dem_so_cau():
    assert count_sentences(GOOD_TEXT) == 3
    assert count_sentences("Một câu. Hai câu! Ba câu? Bốn câu") == 4


def test_nhan_ra_tieng_viet():
    assert is_vietnamese(GOOD_TEXT)
    assert not is_vietnamese("Your CV matches the job because of Python.")


def test_phat_hien_ky_nang_ngoai_du_lieu():
    text = "Bạn đã có Python, SQL và còn biết Kubernetes."

    assert find_unsupported_skills(text, ["Python", "SQL"], []) == ["Kubernetes"]


def test_tim_so_diem_trong_loi_giai_thich():
    assert find_score_numbers("Bạn đạt 72/100, mức khớp kỹ năng 76 điểm.") == [72, 76]
    assert find_score_numbers("Điểm tổng là 72.4 nên phù hợp.") == [72]
    assert find_score_numbers("Bạn có 2 năm kinh nghiệm.") == []


def test_phat_hien_lot_thong_tin_ca_nhan():
    values = ["Trần Thị Bích Ngọc", "0987654321"]

    assert has_personal_data("Liên hệ a@example.com", [])
    assert has_personal_data("Bạn TRAN THI BICH NGOC phù hợp", values)
    assert has_personal_data("Gọi 0987 654 321", values)
    assert not has_personal_data(GOOD_TEXT, values)


def test_loi_giai_thich_tot_dat_moi_tieu_chi():
    check = check_explanation(GOOD_TEXT, CASE)

    assert check.faithful
    assert check.issues() == []
    assert check.matched_mentioned == ["Python", "SQL"]
    assert check.missing_mentioned == ["Docker"]


def test_loi_giai_thich_sai_diem_va_bia_ky_nang_bi_danh_dau():
    text = (
        "Bạn đạt 95/100 điểm. Bạn giỏi Python và Kubernetes. "
        "Hãy học thêm để tốt hơn."
    )

    check = check_explanation(text, CASE)

    assert not check.faithful
    assert not check.score_ok
    assert check.unsupported_skills == ["Kubernetes"]
    assert not check.mentions_missing_ok


def test_nhan_ten_tieng_viet_cua_ky_nang():
    case = {**CASE, "matched_skills": ["Communication"], "missing_skills": []}
    text = "Bạn đạt 72/100 điểm. Bạn giao tiếp tốt. Hãy làm rõ kinh nghiệm."

    check = check_explanation(text, case)

    assert check.matched_mentioned == ["Communication"]
    assert check.unsupported_skills == []


def test_khong_sinh_duoc_thi_ghi_nhan():
    check = check_explanation(None, CASE)

    assert not check.generated
    assert check.issues() == ["không sinh được"]


def test_bo_du_lieu_danh_gia_hop_le():
    cases = ev.load_cases()
    ids = [case["id"] for case in cases]

    assert len(cases) >= 20
    assert len(ids) == len(set(ids))

    for case in cases:
        expected = round(0.8 * case["semantic_score"] + 0.2 * case["skill_score"], 1) if case["matched_skills"] or case["missing_skills"] else case["semantic_score"]
        assert case["overall_score"] == expected
        skills = case["matched_skills"] + case["missing_skills"]
        assert set(skills) <= set(SKILL_ALIASES), case["id"]


def test_cau_lenh_cua_ca_co_thong_tin_ca_nhan_da_duoc_an():
    case = next(c for c in ev.load_cases() if c["personal_values"])

    prompt = ev.match_explanation.build_user_prompt(ev.build_case_input(case))

    assert not has_personal_data(prompt, case["personal_values"])


def test_chay_danh_gia_bang_llm_gia():
    cases = ev.load_cases()[:3]

    results = ev.evaluate_cases(
        cases,
        generate=fake_generator,
        sleep=no_sleep,
        log=lambda _message: None,
    )
    summary = ev.summarize(results)

    assert len(results) == 3
    assert summary["generated"] == 3
    assert summary["generated_rate"] == 1.0


def test_thu_lai_khi_llm_loi():
    calls = []

    def flaky(_system, _user):
        calls.append(1)

        if len(calls) == 1:
            raise llm_client.LLMError("429")

        return GOOD_TEXT

    text, _latency, error = ev.generate_for_case(CASE, flaky, 2, 0, no_sleep)

    assert text == GOOD_TEXT
    assert error is None
    assert len(calls) == 2


def test_het_luot_thu_thi_ghi_loi():
    def broken(_system, _user):
        raise llm_client.LLMError("het gio")

    text, _latency, error = ev.generate_for_case(CASE, broken, 1, 0, no_sleep)

    assert text is None
    assert error == "het gio"


def make_results():
    return ev.evaluate_cases(
        ev.load_cases()[:2],
        generate=fake_generator,
        sleep=no_sleep,
        log=lambda _message: None,
    )


def test_ghi_va_doc_lai_bang_cham_tay(tmp_path):
    path = tmp_path / "review.csv"
    ev.write_review(make_results(), path)

    rows = ev.read_review(path)

    assert [row["ma"] for row in rows] == ["C01", "C02"]
    assert rows[0]["loi_giai_thich"] == GOOD_TEXT
    assert not ev.has_ratings(rows)


# Bảng mã Windows cho tiếng Việt: chữ nào không có sẵn thì lưu dạng tổ hợp.
def encode_cp1258(text: str) -> bytes:
    result = b""

    for char in text:
        try:
            result += char.encode("cp1258")
        except UnicodeEncodeError:
            result += unicodedata.normalize("NFD", char).encode("cp1258")

    return result


def test_doc_bang_cham_tay_excel_luu_bang_dau_cham_phay(tmp_path):
    path = tmp_path / "review.csv"
    content = (
        "ma;tinh_huong;dung_du_lieu;huu_ich;de_hieu;ghi_chu\n"
        "C01;Khá;5;4;4;\n"
        "C02;Chào bạn;4;3;5;ghi chú\n"
        "C03;Chưa làm;;;;\n"
    )
    path.write_bytes(encode_cp1258(content))

    rows = ev.read_review(path)
    summary = ev.summarize_review(rows)

    assert ev.has_ratings(rows)
    assert summary["rated_cases"] == 2
    assert summary["averages"] == {
        "dung_du_lieu": 4.5,
        "huu_ich": 3.5,
        "de_hieu": 4.5,
    }


def test_diem_ngoai_thang_bi_bo_qua():
    assert ev.parse_rating("6") is None
    assert ev.parse_rating("abc") is None
    assert ev.parse_rating("4,0") == 4


def test_bao_cao_co_du_cac_phan():
    meta = {
        "model": "fake-model",
        "provider_host": "llm.example.com",
        "explanation_version": "llm-explanation-v1",
        "temperature": 0.3,
        "evaluated_at": "2026-01-01 00:00",
        "total_cases": 2,
    }
    review = {
        "rated_cases": 2,
        "averages": {"dung_du_lieu": 4.5, "huu_ich": 4.0, "de_hieu": 5.0},
    }

    report = ev.build_report(meta, make_results(), review)

    assert "## Kiểm tra tự động" in report
    assert "| C01 |" in report
    assert "| Đúng dữ liệu | 4.5 |" in report
    assert GOOD_TEXT in report


@pytest.fixture()
def output_paths(tmp_path, monkeypatch):
    monkeypatch.setattr(ev, "RESULTS_PATH", tmp_path / "results.json")
    monkeypatch.setattr(ev, "REVIEW_PATH", tmp_path / "review.csv")
    monkeypatch.setattr(ev, "REPORT_PATH", tmp_path / "report.md")

    return tmp_path


def test_chua_cau_hinh_llm_thi_dung_lai(output_paths):
    assert ev.main([]) == 1
    assert not (output_paths / "report.md").exists()


def test_viet_lai_bao_cao_tu_ket_qua_da_luu(output_paths, monkeypatch):
    ev.save_results(make_results(), {
        "model": "fake-model",
        "provider_host": "llm.example.com",
        "explanation_version": "llm-explanation-v1",
        "temperature": 0.3,
        "evaluated_at": "2026-01-01 00:00",
        "total_cases": 2,
    }, output_paths / "results.json")

    assert ev.main(["--report-only"]) == 0

    report = (output_paths / "report.md").read_text(encoding="utf-8")
    assert "Chưa chấm" in report


def test_khong_ghi_de_bang_da_cham_tay(output_paths, monkeypatch):
    from tests.llm_fakes import install_fake_llm

    install_fake_llm(monkeypatch, reply=GOOD_TEXT)
    monkeypatch.setattr(ev.time, "sleep", no_sleep)
    review_path = output_paths / "review.csv"
    review_path.write_text("ma,dung_du_lieu,huu_ich,de_hieu\nC01,5,5,5\n", encoding="utf-8")

    assert ev.main(["--limit", "2", "--delay", "0"]) == 0

    assert review_path.read_text(encoding="utf-8").startswith("ma,dung_du_lieu")
    results = json.loads((output_paths / "results.json").read_text(encoding="utf-8"))
    assert len(results["results"]) == 2
    assert "| Đúng dữ liệu | 5.0 |" in (output_paths / "report.md").read_text(
        encoding="utf-8"
    )
