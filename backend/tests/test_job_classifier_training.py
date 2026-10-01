"""Kiểm thử script huấn luyện mô hình nhóm nghề cho tin tuyển dụng.

Không cần VietJobs thật hay Sentence Transformers: dữ liệu giả được ghi vào thư
mục tạm, hàm sinh vector được thay bằng hàm băm từ (tests/industry_fakes.py).
"""

import csv
import json
import random

import joblib
import numpy as np
import pytest

from app import embedding, industry_classifier
from app.industry_labels import labels_in_groups
from app.job_domains import DOMAIN_LABELS
from ml import train_job_classifier as job_train
from ml import training
from tests.industry_fakes import FAKE_MODEL_NAME, fake_vector


# Mỗi nhóm nghề giả có bộ từ riêng để mô hình học được.
DOMAIN_WORDS = {
    "công_nghệ_thông_tin_kỹ_thuật_số": ["python", "java", "api", "server", "database"],
    "tài_chính_kế_toán_ngân_hàng_bảo_hiểm": ["ketoan", "thue", "hachtoan", "congno", "sochi"],
    "du_lịch_nhà_hàng_khách_sạn_dịch_vụ": ["bep", "monan", "phucvu", "khachsan", "letan"],
    "logistics_vận_tải_chuỗi_cung_ứng": ["kho", "vanchuyen", "giaohang", "xetai", "tonkho"],
}
COMMON = ["congty", "tuyendung", "luong", "phucloi", "kinhnghiem"]


def fake_job(category: str, seed: int) -> dict[str, str]:
    generator = random.Random(f"{category}-{seed}")
    words = DOMAIN_WORDS[category] * 3 + COMMON
    body = " ".join(generator.choice(words) for _ in range(40))

    return {
        "job_title": f"Nhân viên {seed}",
        "description": body,
        "requirements_text": "Yêu cầu có kinh nghiệm",
        "category": category,
    }


def write_vietjobs(path, rows):
    columns = ["job_title", "description", "requirements_text", "category", "salary"]

    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()

        for row in rows:
            writer.writerow({column: row.get(column, "") for column in columns})


@pytest.fixture()
def fake_encoder(monkeypatch):
    monkeypatch.setattr(embedding, "encode_texts", lambda texts: [fake_vector(text) for text in texts])
    monkeypatch.setattr(embedding, "get_model_name", lambda: FAKE_MODEL_NAME)
    monkeypatch.setattr(training, "N_JOBS", 1)
    monkeypatch.setattr(training, "C_VALUES", [1.0])


@pytest.fixture()
def output_paths(tmp_path, monkeypatch):
    monkeypatch.setattr(job_train, "MODELS_DIR", tmp_path / "models")
    monkeypatch.setattr(job_train, "MODEL_FILE", tmp_path / "models" / "job_classifier.joblib")
    monkeypatch.setattr(job_train, "MODEL_INFO_FILE", tmp_path / "models" / "job_classifier.json")
    monkeypatch.setattr(job_train, "REPORT_FILE", tmp_path / "job-classifier-results.md")
    monkeypatch.setattr(job_train, "TRAIN_CACHE", tmp_path / "cache" / "train.npz")
    monkeypatch.setattr(job_train, "TEST_CACHE", tmp_path / "cache" / "test.npz")

    return tmp_path


# ---- Dữ liệu ----


def test_build_records_maps_cleans_and_filters():
    long_text = " ".join(["python"] * 30)
    rows = [
        {"job_title": "Dev", "description": long_text, "requirements_text": "", "category": "công_nghệ_thông_tin"},
        {"job_title": "Dev", "description": long_text, "requirements_text": "", "category": "công_nghệ_thông_tin"},
        {"job_title": "Ngắn", "description": "ít chữ", "requirements_text": "", "category": "công_nghệ_thông_tin"},
        {"job_title": "Lạ", "description": long_text, "requirements_text": "", "category": "thu_cung"},
        {
            "job_title": "Kế toán",
            "description": long_text + " email ketoan@example.com",
            "requirements_text": "",
            "category": "tài_chính_kế_toán",
        },
    ]

    records, stats = job_train.build_records(rows)

    assert [record["label"] for record in records] == ["it", "finance"]
    assert records[0]["id"] == "job-1"
    assert records[0]["text"].startswith("Dev ")
    # Văn bản được làm sạch giống lúc dự đoán: email bị bỏ.
    assert "@" not in records[1]["text"]
    assert stats == {
        "total": 5,
        "unknown_category": 1,
        "too_short": 1,
        "duplicate": 1,
        "kept": 2,
    }


def test_cap_per_domain_is_repeatable():
    records = [{"id": str(index), "label": "it" if index < 10 else "hr_legal", "text": "x"} for index in range(13)]

    first = job_train.cap_per_domain(records, 4)

    assert first == job_train.cap_per_domain(records, 4)
    assert sum(record["label"] == "it" for record in first) == 4
    assert sum(record["label"] == "hr_legal" for record in first) == 3
    assert len(job_train.cap_per_domain(records, None)) == 13


# ---- So bộ lọc ----


def test_top_two_orders_by_probability():
    probabilities = [[0.1, 0.6, 0.3], [0.5, 0.2, 0.3]]

    assert job_train.top_two(probabilities, ["a", "b", "c"]) == [["b", "c"], ["a", "c"]]


def test_label_set_from_domains():
    assert job_train.label_set_from_domains(["it", "finance"]) == (
        DOMAIN_LABELS["it"] | DOMAIN_LABELS["finance"]
    )
    # Nhóm nghề không có ngành CV tương ứng thì tin luôn được giữ.
    assert job_train.label_set_from_domains(["it", "logistics"]) is None


def test_keeps():
    assert job_train.keeps(None, {"HR"}) is True
    assert job_train.keeps({"HR", "ADVOCATE"}, {"HR"}) is True
    assert job_train.keeps({"SALES"}, {"HR"}) is False


def test_filter_metrics_counts_kept_and_excluded():
    true_domains = ["it", "it", "logistics"]
    job_sets = [{"INFORMATION-TECHNOLOGY"}, {"SALES", "HR"}, None]

    metrics = job_train.filter_metrics(true_domains, job_sets)

    # Nhóm logistics không có ngành CV tương ứng nên không được tính.
    assert metrics["jobs"] == 2
    assert metrics["kept_same_field"] == 0.5
    assert metrics["kept_by_domain"] == {"it": 0.5}
    # Tỉ lệ luôn giữ chỉ tính trên các tin được đo.
    assert metrics["always_kept"] == 0.0
    # Tin thứ nhất bị loại với mọi lĩnh vực khác; tin thứ hai lọt vào lĩnh vực
    # kinh doanh và nhân sự nên không được tính là loại đúng ở hai chỗ đó.
    assert 0 < metrics["excluded_other_field"] < 1


def test_filter_metrics_when_every_job_is_always_kept():
    metrics = job_train.filter_metrics(["it", "finance"], [None, None])

    assert metrics["kept_same_field"] == 1.0
    assert metrics["excluded_other_field"] == 0.0
    assert metrics["always_kept"] == 1.0


class FakePipeline:
    def __init__(self, classes, probabilities):
        self.classes_ = np.array(classes)
        self.probabilities = probabilities

    def predict_proba(self, _features):
        return np.array(self.probabilities)


def test_old_and_new_label_sets():
    old = FakePipeline(["HR", "SALES", "INFORMATION-TECHNOLOGY"], [[0.2, 0.3, 0.5]])
    new = FakePipeline(["it", "finance", "logistics"], [[0.7, 0.2, 0.1], [0.1, 0.3, 0.6]])

    assert job_train.old_label_sets(old, None) == [labels_in_groups({"it", "sales"})]
    assert job_train.new_label_sets(new, None) == [
        DOMAIN_LABELS["it"] | DOMAIN_LABELS["finance"],
        None,
    ]


# ---- Chạy toàn bộ script với dữ liệu và mô hình giả ----


def write_dataset(tmp_path, per_domain=20):
    folder = tmp_path / "vietjobs"
    folder.mkdir()
    rows = [
        fake_job(category, seed)
        for category in DOMAIN_WORDS
        for seed in range(per_domain)
    ]
    write_vietjobs(folder / "vietjobs.csv", rows)

    return folder


def test_main_trains_saves_model_and_writes_report(tmp_path, fake_encoder, output_paths):
    folder = write_dataset(tmp_path)

    assert job_train.main(["--file", str(folder)]) == 0

    saved = joblib.load(tmp_path / "models" / "job_classifier.joblib")
    info = json.loads((tmp_path / "models" / "job_classifier.json").read_text(encoding="utf-8"))
    report = (tmp_path / "job-classifier-results.md").read_text(encoding="utf-8")

    assert info["config"].startswith("embedding-")
    assert info["embedding_model"] == FAKE_MODEL_NAME
    assert sorted(info["labels"]) == ["finance", "it", "logistics", "tourism"]
    assert info["domain_labels"]["logistics"] == []
    assert saved["info"] == info
    assert "## 2. So sánh các cấu hình" in report
    assert "(chọn)" in report
    # conftest.py tắt mô hình ngành của CV nên chưa so được bộ lọc.
    assert "Chưa so sánh được" in report


def test_main_compares_old_and_new_filters(tmp_path, fake_encoder, output_paths, monkeypatch):
    folder = write_dataset(tmp_path)

    # Mô hình CV giả luôn đoán Bán hàng rồi Nhân sự cho mọi tin.
    old_pipeline = FakePipeline(["HR", "SALES", "FOOD-AND-BEVERAGES"], [[0.3, 0.6, 0.1]])

    class OldPipeline:
        classes_ = old_pipeline.classes_

        def predict_proba(self, features):
            return np.array([[0.3, 0.6, 0.1]] * len(features))

    monkeypatch.setattr(
        industry_classifier,
        "load_classifier",
        lambda: industry_classifier.LoadedClassifier(OldPipeline(), {}, "cu-v1"),
    )

    assert job_train.main(["--file", str(folder)]) == 0

    report = (tmp_path / "job-classifier-results.md").read_text(encoding="utf-8")

    assert "| Giữ đúng: tin còn lại cho CV cùng lĩnh vực | 0.0% |" in report
    assert "Chưa so sánh được" not in report


def test_main_without_embedding_model_only_runs_tfidf(tmp_path, output_paths, monkeypatch):
    folder = write_dataset(tmp_path)
    monkeypatch.setattr(training, "N_JOBS", 1)
    monkeypatch.setattr(training, "C_VALUES", [1.0])

    # conftest.py tắt mô hình embedding nên chỉ có cách dự phòng.
    assert job_train.main(["--file", str(folder)]) == 0

    report = (tmp_path / "job-classifier-results.md").read_text(encoding="utf-8")

    assert "TF-IDF + Logistic Regression" in report
    assert "Embedding" not in report.split("## 2.")[1].split("## 4.")[0]
    assert not (tmp_path / "models" / "job_classifier.joblib").exists()


def test_main_stops_without_data(tmp_path, output_paths, monkeypatch, capsys):
    monkeypatch.setattr(job_train, "VIETJOBS_DIR", tmp_path / "khong-co")

    assert job_train.main([]) == 1
    assert "Chưa có file CSV" in capsys.readouterr().out
