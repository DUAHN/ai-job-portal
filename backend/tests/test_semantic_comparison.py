"""Kiểm thử script so sánh điểm ngữ nghĩa (ml/compare_semantic_scoring.py).

Dùng bộ sinh vector giả (tests/industry_fakes.py), file ResumeAtlas và VietJobs giả
trong thư mục tạm.
"""

import csv

import numpy as np
import pytest

from ml import compare_semantic_scoring as compare
from ml import dataset
from tests.industry_fakes import fake_cv_text, install_fake_encoder


IT = "INFORMATION-TECHNOLOGY"

# Nhóm nghề VietJobs và ngành CV giả có cùng bộ từ vựng.
CATEGORIES = {
    "công_nghệ_thông_tin_kỹ_thuật_số": IT,
    "tài_chính_kế_toán_ngân_hàng_bảo_hiểm": "ACCOUNTANT",
    "du_lịch_nhà_hàng_khách_sạn": "FOOD-AND-BEVERAGES",
    "logistics_vận_tải_chuỗi_cung_ứng": "FOOD-AND-BEVERAGES",
}


def write_vietjobs(path, per_category=20):
    columns = ["job_title", "description", "requirements_text", "category"]

    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()

        for category, label in CATEGORIES.items():
            for index in range(per_category):
                writer.writerow({
                    "job_title": f"Tin {index}",
                    "description": fake_cv_text(label, words=40, seed=f"{category}-{index}"),
                    "requirements_text": "",
                    "category": category,
                })

    return path


def write_cvs(path, per_label=4, prefix="en"):
    records = [
        {"id": f"{prefix}-{label}-{index}", "label": label, "text": fake_cv_text(label, words=48, seed=f"{prefix}{index}")}
        for label in (IT, "ACCOUNTANT", "FOOD-AND-BEVERAGES")
        for index in range(per_label)
    ]
    dataset.write_records(path, records)

    return path


@pytest.fixture()
def paths(tmp_path, monkeypatch):
    en = write_cvs(tmp_path / "processed" / "test.csv")
    jobs = write_vietjobs(tmp_path / "vietjobs.csv")
    monkeypatch.setattr(dataset, "TEST_FILE", en)
    monkeypatch.setattr(dataset, "VI_TEST_FILE", tmp_path / "private" / "vi_test.csv")
    monkeypatch.setattr(compare, "OUTPUT_DIR", tmp_path / "out")
    monkeypatch.setattr(compare, "RESULTS_PATH", tmp_path / "out" / "results.json")
    monkeypatch.setattr(compare, "REPORT_PATH", tmp_path / "report.md")

    return {"en": en, "jobs": jobs, "tmp": tmp_path}


# ---- Chỉ số ----


def test_auc_counts_ties_as_half():
    assert compare.auc(np.array([3.0, 2.0]), np.array([1.0])) == 1.0
    assert compare.auc(np.array([1.0]), np.array([2.0])) == 0.0
    assert compare.auc(np.array([1.0]), np.array([1.0])) == 0.5


def test_ranking_metrics():
    scores = np.array([90.0, 80.0, 70.0, 60.0])
    mask = np.array([False, True, False, True])

    metrics = compare.ranking_metrics(scores, mask, top_n=2)

    assert metrics["precision_at_n"] == 0.5
    assert metrics["reciprocal_rank"] == 0.5


def test_band_shares_follow_display_levels():
    shares = compare.band_shares(np.array([80.0, 75.0, 60.0, 30.0, 10.0]))

    assert shares == {
        "Từ 75": 0.4,
        "50 đến dưới 75": 0.2,
        "30 đến dưới 50": 0.2,
        "Dưới 30": 0.2,
    }


def test_score_matrix_is_clipped_percentage():
    cvs = np.array([[1.0, 0.0]])
    jobs = np.array([[1.0, 0.0], [-1.0, 0.0]])

    assert compare.score_matrix(cvs, jobs).tolist() == [[100.0, 0.0]]


def test_summarize_skips_cv_without_relevant_job():
    cvs = [{"label": "EDUCATION"}, {"label": IT}]
    jobs = [{"label": "it"}, {"label": "finance"}]
    matrix = np.array([[50.0, 40.0], [70.0, 20.0]])

    summary = compare.summarize(matrix, cvs, jobs, [0, 1])

    assert summary["cv_count"] == 1
    assert summary["gap"] == 50.0
    assert summary["auc"] == 1.0


def test_verdict_depends_on_auc():
    old = {"gap": 10.0, "auc": 0.70, "relevant_mean": 50.0, "irrelevant_mean": 40.0}

    better = compare.verdict(old, {**old, "auc": 0.80})
    same = compare.verdict(old, {**old, "relevant_mean": 70.0, "irrelevant_mean": 60.0})
    worse = compare.verdict(old, {**old, "auc": 0.60})

    assert "tốt hơn" in better
    assert "nâng đều" in same and "+20.0" in same
    assert "kém hơn" in worse
    assert "gần như nhau" in compare.verdict(old, old)


# ---- Dữ liệu ----


def test_sample_per_label_is_repeatable():
    records = [{"id": f"{label}-{index}", "label": label} for label in "AB" for index in range(10)]

    first = compare.sample_per_label(records, 3)

    assert len(first) == 6
    assert first == compare.sample_per_label(list(reversed(records)), 3)


def test_load_jobs_uses_test_split_and_skips_unmapped_domains(paths):
    jobs = compare.load_jobs(compare.read_vietjobs(paths["jobs"]), per_domain=3)

    assert {job["label"] for job in jobs} == {"it", "finance", "tourism"}
    assert all(len([job for job in jobs if job["label"] == code]) <= 3 for code in ("it", "finance", "tourism"))


def test_load_cvs_adds_vietnamese_group_when_present(paths):
    vi = write_cvs(paths["tmp"] / "private" / "vi_test.csv", per_label=1, prefix="vi")

    cvs = compare.load_cvs(paths["en"], vi, per_label=2)

    assert sum(cv["group"] == compare.GROUP_EN for cv in cvs) == 6
    assert sum(cv["group"] == compare.GROUP_VI for cv in cvs) == 3


# ---- Chạy toàn bộ ----


def test_main_writes_report_without_cv_text(paths, monkeypatch, capsys):
    install_fake_encoder(monkeypatch)

    assert compare.main(["--file", str(paths["jobs"]), "--jobs-per-domain", "4"]) == 0

    report = compare.REPORT_PATH.read_text(encoding="utf-8")

    assert "AUC" in report and "Khoảng cách" in report
    assert "CV tiếng Anh từ ResumeAtlas" in report
    assert "khác ngôn ngữ" in report
    assert "python" not in report  # không lộ nội dung CV hay tin
    assert compare.RESULTS_PATH.is_file()
    assert "Báo cáo:" in capsys.readouterr().out


def test_fake_data_is_separable(paths, monkeypatch):
    install_fake_encoder(monkeypatch)
    compare.main(["--file", str(paths["jobs"]), "--jobs-per-domain", "4"])

    import json

    data = json.loads(compare.RESULTS_PATH.read_text(encoding="utf-8"))
    methods = data["groups"]["en"]["methods"]

    # Dữ liệu giả có từ vựng tách biệt nên cả hai cách đều phân biệt tốt.
    assert methods["old"]["auc"] > 0.8
    assert methods["new"]["auc"] > 0.8


def test_main_stops_without_embedding_model(paths, capsys):
    assert compare.main(["--file", str(paths["jobs"])]) == 1
    assert "Không dùng được mô hình embedding" in capsys.readouterr().out


def test_main_stops_without_kaggle_data(paths, monkeypatch, capsys):
    monkeypatch.setattr(dataset, "TEST_FILE", paths["tmp"] / "khong-co.csv")

    assert compare.main([]) == 1
    assert "prepare_data" in capsys.readouterr().out


def test_main_stops_without_vietjobs(paths, monkeypatch, capsys):
    monkeypatch.setattr(compare, "VIETJOBS_DIR", paths["tmp"] / "khong-co")

    assert compare.main([]) == 1
    assert "VietJobs" in capsys.readouterr().out


# ---- Điểm tổng ----


def test_overall_matrix_follows_matching_formula():
    semantic = np.array([[50.0, 50.0]])
    skills = np.array([[1.0, 1.0]])
    has_skills = np.array([True, False])

    overall = compare.overall_matrix(semantic, skills, has_skills)

    assert overall.tolist() == [[70.0, 50.0]]


def test_skill_matrix_reads_cv_and_job_skills():
    cvs = [{"text": "Kỹ năng: Python, SQL"}, {"text": "Nấu ăn, quản lý bếp"}]
    jobs = [
        {"description": "", "requirements": "Yêu cầu Python và SQL"},
        {"description": "Phục vụ khách", "requirements": ""},
    ]

    values, has_skills = compare.skill_matrix(cvs, jobs)

    assert has_skills.tolist() == [True, False]
    assert values[0, 0] == 1.0
    assert values[1, 0] == 0.0


def test_equivalent_thresholds_keep_share_of_pairs():
    old = np.arange(100, dtype=float)       # 25% cặp từ 75 trở lên
    new = np.arange(100, dtype=float) + 10  # cùng thứ tự, nâng đều 10 điểm

    rows = compare.equivalent_thresholds(old, new)

    assert [row["threshold"] for row in rows] == [75.0, 50.0, 30.0]
    assert rows[0]["old_share"] == 0.25
    assert rows[0]["new_share"] == 0.35
    assert rows[0]["equivalent"] == pytest.approx(85, abs=1)
    assert rows[1]["equivalent"] == pytest.approx(60, abs=1)


def test_equivalent_threshold_unknown_when_nobody_reached_it():
    rows = compare.equivalent_thresholds(np.array([10.0, 20.0]), np.array([30.0, 40.0]))

    assert rows[0]["equivalent"] is None


def test_load_jobs_keeps_description_and_requirements(paths):
    jobs = compare.load_jobs(compare.read_vietjobs(paths["jobs"]), per_domain=2)

    assert all("description" in job and "requirements" in job for job in jobs)
    assert all(job["description"] for job in jobs)


def test_report_has_overall_section(paths, monkeypatch, capsys):
    install_fake_encoder(monkeypatch)

    assert compare.main(["--file", str(paths["jobs"]), "--jobs-per-domain", "4"]) == 0

    report = compare.REPORT_PATH.read_text(encoding="utf-8")
    output = capsys.readouterr().out

    assert "Điểm tổng (có tính kỹ năng)" in report
    assert "Ngưỡng tương đương" in report
    assert "Giới hạn" in report
    assert "AUC điểm tổng" in output
    assert "Ngưỡng 75 tương đương" in output
