"""Kiểm thử script đánh giá phân loại ngành trên tin tuyển dụng.

Không cần bộ VietJobs thật hay mô hình thật: dữ liệu giả được ghi vào thư mục
tạm và bộ phân loại được thay bằng hàm giả.
"""

import csv

import pytest

from app import industry_classifier
from ml import evaluate_job_classification as job_eval


COLUMNS = list(job_eval.REQUIRED_COLUMNS) + ["salary"]


def write_csv(path, rows, columns=COLUMNS):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()

        for row in rows:
            writer.writerow({column: row.get(column, "") for column in columns})

    return path


def job(category, title="Nhân viên", description="Mô tả công việc", requirements="Yêu cầu"):
    return {
        "job_title": title,
        "description": description,
        "requirements_text": requirements,
        "category": category,
    }


# ---- Ánh xạ nhóm nghề ----


@pytest.mark.parametrize(
    ("category", "domain"),
    [
        ("nông_nghiệp_năng_lượng_môi_trường", "agriculture"),
        ("công_nghệ_thông_tin_kỹ_thuật_số", "it"),
        ("Công nghệ thông tin & Kỹ thuật số", "it"),
        ("kỹ_thuật_điện_điện_tử_viễn_thông", "electrical"),
        ("thiết_kế_nghệ_thuật_giải_trí_truyền_thông_báo_chí", "design"),
        ("marketing_truyền_thông_quảng_cáo_nội_dung", "marketing"),
        ("tài_chính_kế_toán_ngân_hàng_bảo_hiểm", "finance"),
        ("kinh_doanh_bán_hàng_chăm_sóc_khách_hàng", "sales"),
        ("sản_xuất_lao_động_phổ_thông_cơ_khí", "manufacturing"),
        ("du_lịch_nhà_hàng_khách_sạn_dịch_vụ", "tourism"),
        ("nhân_sự_hành_chính_pháp_lý_tư_vấn", "hr_legal"),
        ("xây_dựng_kiến_trúc_bất_động_sản", "construction"),
        ("giáo_dục_đào_tạo_nghiên_cứu", "education"),
        ("y_tế_dược_phẩm_công_nghệ_sinh_học", "healthcare"),
        ("logistics_vận_tải_chuỗi_cung_ứng", "logistics"),
        ("ngôn_ngữ_biên_phiên_dịch", "languages"),
        ("nghề_khác", "other"),
    ],
)
def test_vietjobs_categories_are_mapped(category, domain):
    assert job_eval.map_category(category) == domain


def test_unknown_or_empty_category_is_not_mapped():
    assert job_eval.map_category("") is None
    assert job_eval.map_category(None) is None
    assert job_eval.map_category("thu_cung") is None


def test_keyword_must_match_whole_words():
    # "luat" là một từ trong nhóm pháp lý, không được khớp giữa chừng từ khác.
    assert job_eval.map_category("ky_luat_thep") == "hr_legal"
    assert job_eval.map_category("dieu_luatx") is None


def test_every_accepted_label_is_a_model_label():
    from app.industry_labels import INDUSTRY_LABELS

    for labels in job_eval.DOMAIN_LABELS.values():
        assert labels <= set(INDUSTRY_LABELS)


def test_groups_without_matching_labels_are_not_evaluated():
    assert job_eval.is_evaluated("it") is True
    assert job_eval.is_evaluated("logistics") is False
    assert job_eval.is_evaluated("languages") is False
    assert job_eval.is_evaluated("other") is False
    assert job_eval.is_evaluated(None) is False


# ---- Đọc và lấy mẫu ----


def test_read_vietjobs_keeps_required_columns(tmp_path):
    path = write_csv(tmp_path / "vietjobs.csv", [job("nghề_khác")])

    rows = job_eval.read_vietjobs(path)

    assert rows == [job("nghề_khác")]


def test_read_vietjobs_rejects_wrong_file(tmp_path):
    path = write_csv(tmp_path / "sai.csv", [{"title": "x"}], columns=["title"])

    with pytest.raises(ValueError, match="thiếu các cột"):
        job_eval.read_vietjobs(path)


def test_find_vietjobs_file_in_folder(tmp_path):
    folder = tmp_path / "vietjobs"
    (folder / "data").mkdir(parents=True)
    path = write_csv(folder / "data" / "train.csv", [job("nghề_khác")])

    assert job_eval.find_vietjobs_file(folder) == path
    assert job_eval.find_vietjobs_file(path) == path
    assert job_eval.find_vietjobs_file(tmp_path / "khong-co") is None


def test_prepare_rows_counts_groups_and_unknown_categories():
    rows = [
        job("công_nghệ_thông_tin"),
        job("logistics_vận_tải"),
        job("thu_cung"),
        job(""),
    ]

    kept, stats = job_eval.prepare_rows(rows)

    assert [row["domain"] for row in kept] == ["it"]
    assert stats["by_domain"] == {"it": 1, "logistics": 1}
    assert stats["unknown_categories"] == {"thu_cung": 1, "(trống)": 1}
    assert stats["total_rows"] == 4


def test_sampling_is_stratified_and_repeatable():
    rows = (
        [{**job("x"), "domain": "it", "id": index} for index in range(10)]
        + [{**job("x"), "domain": "finance", "id": index} for index in range(3)]
    )

    first = job_eval.sample_rows(rows, per_domain=4)
    second = job_eval.sample_rows(rows, per_domain=4)

    assert first == second
    assert sum(row["domain"] == "it" for row in first) == 4
    assert sum(row["domain"] == "finance" for row in first) == 3
    assert len(job_eval.sample_rows(rows, per_domain=None)) == 13


# ---- Chạy đánh giá với bộ phân loại giả ----


def install_fake_classifier(monkeypatch, answers):
    received = []

    def fake_classify_texts(texts):
        received.extend(texts)

        return [answers(text) for text in texts]

    monkeypatch.setattr(industry_classifier, "classify_texts", fake_classify_texts)

    return received


def prediction(first, second="SALES", confidence=0.6):
    return {
        "label": first,
        "confidence": confidence,
        "top_labels": [
            {"label": first, "confidence": confidence},
            {"label": second, "confidence": 0.2},
            {"label": "HR", "confidence": 0.1},
        ],
        "model_name": "gia-v1",
    }


def test_evaluate_scores_top1_and_top2(monkeypatch):
    def answers(text):
        if "Lập trình" in text:
            return prediction("INFORMATION-TECHNOLOGY", confidence=0.7)

        if "Kế toán" in text:
            return prediction("SALES", second="ACCOUNTANT", confidence=0.3)

        return None

    received = install_fake_classifier(monkeypatch, answers)
    rows = [
        {**job("x", title="Lập trình viên"), "domain": "it"},
        {**job("x", title="Kế toán viên"), "domain": "finance"},
        {**job("x", title="Ngắn"), "domain": "finance"},
    ]

    results = job_eval.evaluate(rows, log=lambda _message: None)
    summary = job_eval.summarize(results)

    # Văn bản gửi đi giống hệt cách hệ thống ghép tiêu đề, mô tả, yêu cầu.
    assert received[0] == "Lập trình viên\nMô tả công việc\nYêu cầu"
    assert [item["top1_hit"] for item in results] == [True, False, False]
    assert [item["top2_hit"] for item in results] == [True, True, False]
    assert summary["total"] == 3
    assert summary["classified"] == 2
    assert summary["top1"] == 0.5
    assert summary["top2"] == 1.0
    assert summary["confident_share"] == 0.5
    assert summary["confident_top1"] == 1.0
    assert summary["per_domain"]["finance"]["count"] == 1


def use_temporary_output(monkeypatch, tmp_path):
    monkeypatch.setattr(job_eval, "VIETJOBS_DIR", tmp_path / "vietjobs")
    monkeypatch.setattr(job_eval, "OUTPUT_DIR", tmp_path / "out")
    monkeypatch.setattr(job_eval, "RESULTS_PATH", tmp_path / "out" / "results.json")
    monkeypatch.setattr(job_eval, "REPORT_PATH", tmp_path / "job-classification-results.md")


def test_main_writes_report(tmp_path, monkeypatch):
    use_temporary_output(monkeypatch, tmp_path)
    (tmp_path / "vietjobs").mkdir()
    write_csv(
        tmp_path / "vietjobs" / "vietjobs.csv",
        [
            job("công_nghệ_thông_tin_kỹ_thuật_số", title="Lập trình viên Python"),
            job("tài_chính_kế_toán_ngân_hàng_bảo_hiểm", title="Kế toán tổng hợp"),
            job("logistics_vận_tải", title="Nhân viên kho"),
            job("thu_cung", title="Chăm sóc thú cưng"),
        ],
    )
    monkeypatch.setattr(industry_classifier, "is_available", lambda: True)
    monkeypatch.setattr(industry_classifier, "load_classifier", lambda: None)
    install_fake_classifier(monkeypatch, lambda text: prediction("INFORMATION-TECHNOLOGY"))

    assert job_eval.main([]) == 0

    report = (tmp_path / "job-classification-results.md").read_text(encoding="utf-8")

    assert "## Kết quả tổng hợp" in report
    assert "| Top-1 đúng | 50.0% |" in report
    assert "Công nghệ thông tin, kỹ thuật số" in report
    assert "`thu_cung` (1)" in report
    assert (tmp_path / "out" / "results.json").is_file()


def test_main_stops_without_data_file(tmp_path, monkeypatch, capsys):
    use_temporary_output(monkeypatch, tmp_path)

    assert job_eval.main([]) == 1
    assert "Chưa có file CSV" in capsys.readouterr().out


def test_main_stops_when_model_is_unavailable(tmp_path, monkeypatch, capsys):
    use_temporary_output(monkeypatch, tmp_path)
    (tmp_path / "vietjobs").mkdir()
    write_csv(tmp_path / "vietjobs" / "vietjobs.csv", [job("nghề_khác")])

    # conftest.py tắt mô hình phân loại nên mô hình không dùng được.
    assert job_eval.main([]) == 1
    assert "chưa dùng được" in capsys.readouterr().out
