"""Kiểm thử phần chuẩn bị dữ liệu cho mô hình phân loại nhóm ngành.

Mọi dữ liệu đều được tạo ngay trong test và ghi vào thư mục tạm của pytest.
Không dùng CV thật, không đọc thư mục backend/data/.
"""

import csv

import pytest

from app.industry_labels import (
    INDUSTRY_GROUPS,
    INDUSTRY_LABELS,
    LABEL_GROUPS,
    expand_to_groups,
    group_display_name,
    group_of,
    label_display_name,
    labels_in_groups,
    normalize_label,
)
from app.industry_text import (
    MAX_CLASSIFIER_TEXT_LENGTH,
    clean_classifier_text,
    count_words,
)
from ml import dataset
from tests.helpers import build_pdf_bytes


# Một đoạn CV giả đủ dài để vượt qua ngưỡng số từ tối thiểu.
def fake_resume(topic: str, words: int = 40) -> str:
    return " ".join(f"{topic}{index}" for index in range(words))


# Ghi một file giống train.csv của ResumeAtlas (hai cột Category và Text).
def write_atlas_file(path, rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=["Category", "Text"])
        writer.writeheader()

        for row in rows:
            writer.writerow(row)


# Tạo nhiều CV giả cho nhiều ngành, mỗi ngành cùng số lượng.
def make_records(labels: list[str], per_label: int) -> list[dict[str, str]]:
    return [
        {
            "id": f"{label}-{index}",
            "label": label,
            "text": fake_resume(f"{label.lower()}-{index}-"),
        }
        for label in labels
        for index in range(per_label)
    ]


# ---- Nhãn ngành ----

def test_there_are_forty_three_labels_with_vietnamese_names():
    assert len(INDUSTRY_LABELS) == 43
    assert all(name.strip() for name in INDUSTRY_LABELS.values())


def test_every_label_belongs_to_exactly_one_group():
    grouped = [
        label
        for _name, labels in INDUSTRY_GROUPS.values()
        for label in labels
    ]

    assert sorted(grouped) == sorted(INDUSTRY_LABELS)
    assert set(LABEL_GROUPS) == set(INDUSTRY_LABELS)


def test_group_helpers():
    assert group_of("JAVA-DEVELOPER") == "it"
    assert group_of("ETL-DEVELOPER") == "data"
    assert group_of("Astronaut") is None
    assert group_display_name("data") == "Dữ liệu"
    assert group_display_name("zzz") == "zzz"
    assert labels_in_groups({"data"}) == {
        "DATA-SCIENCE", "SQL-DEVELOPER", "DATABASE", "ETL-DEVELOPER",
    }


def test_expand_to_groups_adds_labels_of_same_group():
    expanded = expand_to_groups({"JAVA-DEVELOPER", "ACCOUNTANT"})

    assert "DOTNET-DEVELOPER" in expanded
    assert "BANKING" in expanded
    assert "DATABASE" not in expanded
    # Nhãn lạ được giữ nguyên.
    assert expand_to_groups({"X"}) == {"X"}


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("INFORMATION-TECHNOLOGY", "INFORMATION-TECHNOLOGY"),
        ("information technology", "INFORMATION-TECHNOLOGY"),
        ("  building_and construction ", "BUILDING-AND-CONSTRUCTION"),
        ("Human Resources", "HUMAN-RESOURCES"),
        ("Astronaut", None),
        ("", None),
        (None, None),
    ],
)
def test_normalize_label(raw, expected):
    assert normalize_label(raw) == expected


def test_label_display_name():
    assert label_display_name("ACCOUNTANT") == "Kế toán"
    assert label_display_name("UNKNOWN") == "UNKNOWN"


# ---- Làm sạch văn bản ----

def test_clean_text_removes_personal_contacts():
    text = (
        "Nguyen Van A email nguyenvana@example.com "
        "phone 0912 345 678 or +84 912.345.678 or (555) 123-4567 "
        "site https://example.com/profile www.example.org "
        "Accountant with 5 years experience"
    )

    cleaned = clean_classifier_text(text)

    assert "@" not in cleaned
    assert "0912" not in cleaned
    assert "555" not in cleaned
    assert "http" not in cleaned
    assert "www" not in cleaned
    assert "Accountant with 5 years experience" in cleaned


def test_clean_text_keeps_year_ranges():
    cleaned = clean_classifier_text("Ke toan vien 2018 - 2020, 2020-2023")

    assert "2018 - 2020" in cleaned
    assert "2020-2023" in cleaned


def test_clean_text_collapses_whitespace_and_keeps_vietnamese():
    cleaned = clean_classifier_text("  Kế   toán\n\n\ttổng hợp \x00 ")

    assert cleaned == "Kế toán tổng hợp"


def test_clean_text_handles_empty_and_long_input():
    assert clean_classifier_text(None) == ""
    assert clean_classifier_text("   ") == ""
    assert len(clean_classifier_text("a " * 50_000)) == (
        MAX_CLASSIFIER_TEXT_LENGTH
    )


def test_count_words():
    assert count_words("") == 0
    assert count_words("một hai ba") == 3


# ---- Dữ liệu ResumeAtlas ----

def test_read_resume_atlas_rows(tmp_path):
    path = tmp_path / "resume_atlas.csv"
    write_atlas_file(path, [
        {"Category": "Human Resources", "Text": "text," * 5},
    ])

    rows = dataset.read_resume_atlas_rows(path)

    assert rows[0]["Category"] == "Human Resources"
    assert rows[0]["Text"] == "text," * 5


def test_read_resume_atlas_rows_rejects_wrong_columns(tmp_path):
    path = tmp_path / "resume_atlas.csv"
    path.write_text("name,job\nA,B\n", encoding="utf-8")

    with pytest.raises(ValueError):
        dataset.read_resume_atlas_rows(path)


def test_read_resume_atlas_rows_accepts_very_long_field(tmp_path):
    path = tmp_path / "resume_atlas.csv"
    long_text = "x" * 300_000
    write_atlas_file(path, [{"Category": "Sales", "Text": long_text}])

    rows = dataset.read_resume_atlas_rows(path)

    assert len(rows[0]["Text"]) == 300_000


def test_clean_resume_atlas_rows_drops_bad_rows():
    rows = [
        {"Category": "Human Resources", "Text": fake_resume("hr")},
        {"Category": "Human Resources", "Text": fake_resume("hr")},
        {"Category": "Human Resources", "Text": "too short"},
        {"Category": "Astronaut", "Text": fake_resume("x")},
        {"Category": "food and beverages", "Text": fake_resume("chef")},
    ]

    records, stats = dataset.clean_resume_atlas_rows(rows)

    assert [record["id"] for record in records] == ["atlas-00001", "atlas-00005"]
    assert records[1]["label"] == "FOOD-AND-BEVERAGES"
    assert stats == {
        "total": 5,
        "unknown_label": 1,
        "too_short": 1,
        "duplicate": 1,
        "near_duplicate": 0,
        "conflicting_label": 0,
        "kept": 2,
    }


def test_clean_resume_atlas_rows_duplicate_ignores_case():
    rows = [
        {"Category": "Sales", "Text": fake_resume("Sales")},
        {"Category": "Sales", "Text": fake_resume("SALES")},
    ]

    records, stats = dataset.clean_resume_atlas_rows(rows)

    assert len(records) == 1
    assert stats["duplicate"] == 1


def test_clean_resume_atlas_rows_drops_cv_with_conflicting_labels():
    same_text = fake_resume("same")
    rows = [
        {"Category": "Sales", "Text": same_text},
        {"Category": "Finance", "Text": same_text},
        {"Category": "Banking", "Text": fake_resume("other")},
    ]

    records, stats = dataset.clean_resume_atlas_rows(rows)

    assert [record["label"] for record in records] == ["BANKING"]
    assert stats["conflicting_label"] == 2


def test_clean_resume_atlas_rows_drops_near_duplicates():
    start = fake_resume("cv", words=dataset.NEAR_DUPLICATE_WORDS)
    rows = [
        {"Category": "Sales", "Text": start + " cuoi mot" * 10},
        {"Category": "Sales", "Text": start + " cuoi hai" * 10},
        {"Category": "Finance", "Text": fake_resume("khac")},
    ]

    records, stats = dataset.clean_resume_atlas_rows(rows)

    assert [record["label"] for record in records] == ["SALES", "FINANCE"]
    assert stats["near_duplicate"] == 1


# ---- Tải dữ liệu ----

def test_download_file_writes_destination_and_cleans_temp(tmp_path):
    from ml import download_resume_atlas

    source = tmp_path / "source.csv"
    source.write_text("Category,Text\nSales,abc\n", encoding="utf-8")
    destination = tmp_path / "raw" / "resume_atlas.csv"

    size = download_resume_atlas.download_file(source.as_uri(), destination)

    assert size == source.stat().st_size
    assert destination.read_text(encoding="utf-8") == source.read_text(
        encoding="utf-8"
    )
    assert not list(destination.parent.glob("*.part"))


def test_download_script_skips_existing_file(tmp_path, monkeypatch, capsys):
    from ml import download_resume_atlas

    destination = tmp_path / "resume_atlas.csv"
    destination.write_text("keep", encoding="utf-8")
    monkeypatch.setattr(dataset, "RESUME_ATLAS_FILE", destination)

    assert download_resume_atlas.main([]) == 0
    assert destination.read_text(encoding="utf-8") == "keep"
    assert "bỏ qua" in capsys.readouterr().out


def test_download_script_rejects_wrong_file(tmp_path, monkeypatch):
    from ml import download_resume_atlas

    source = tmp_path / "source.csv"
    source.write_text("name,job\nA,B\n", encoding="utf-8")
    destination = tmp_path / "raw" / "resume_atlas.csv"
    monkeypatch.setattr(dataset, "RESUME_ATLAS_URL", source.as_uri())
    monkeypatch.setattr(dataset, "RESUME_ATLAS_FILE", destination)

    assert download_resume_atlas.main(["--force"]) == 1
    assert not destination.exists()


def test_download_script_reports_network_error(tmp_path, monkeypatch, capsys):
    from ml import download_resume_atlas

    monkeypatch.setattr(
        dataset,
        "RESUME_ATLAS_URL",
        (tmp_path / "missing.csv").as_uri(),
    )
    monkeypatch.setattr(dataset, "RESUME_ATLAS_FILE", tmp_path / "x.csv")

    assert download_resume_atlas.main([]) == 1
    assert "Không tải được" in capsys.readouterr().out


# ---- Chia tập ----

def test_split_keeps_label_ratio_and_does_not_overlap():
    records = make_records(["HUMAN-RESOURCES", "FOOD-AND-BEVERAGES", "SALES"], per_label=10)

    train, test = dataset.split_records(records, test_size=0.2, seed=1)

    assert len(train) == 24
    assert len(test) == 6
    assert dataset.count_by_label(test) == {"FOOD-AND-BEVERAGES": 2, "HUMAN-RESOURCES": 2, "SALES": 2}

    train_ids = {record["id"] for record in train}
    test_ids = {record["id"] for record in test}
    assert not train_ids & test_ids


def test_split_is_repeatable_with_same_seed():
    records = make_records(["HUMAN-RESOURCES", "FOOD-AND-BEVERAGES"], per_label=10)

    first = dataset.split_records(records, seed=7)
    second = dataset.split_records(records, seed=7)

    assert first == second


def test_split_rejects_label_with_single_record():
    records = make_records(["HUMAN-RESOURCES"], per_label=5) + make_records(
        ["FOOD-AND-BEVERAGES"],
        per_label=1,
    )

    with pytest.raises(ValueError, match="FOOD-AND-BEVERAGES"):
        dataset.split_records(records)


def test_write_and_read_records(tmp_path):
    records = make_records(["HUMAN-RESOURCES"], per_label=2)
    records[0]["text"] = 'Có dấu, "ngoặc kép"\nvà xuống dòng'
    path = tmp_path / "nested" / "train.csv"

    dataset.write_records(path, records)

    assert dataset.read_records(path) == records


def test_missing_labels():
    records = make_records(["HUMAN-RESOURCES", "FOOD-AND-BEVERAGES"], per_label=1)

    missing = dataset.missing_labels(records)

    assert "HUMAN-RESOURCES" not in missing
    assert "SALES" in missing
    assert len(missing) == 41


# ---- CV tiếng Việt ----

def write_labels(path, lines: list[str]) -> None:
    path.write_text("file,label\n" + "\n".join(lines) + "\n", encoding="utf-8")


def test_build_vi_records_from_pdf_and_txt(tmp_path):
    cv_dir = tmp_path / "cvs"
    cv_dir.mkdir()
    (cv_dir / "Nguyen Van A.pdf").write_bytes(
        build_pdf_bytes("\n".join(["Ke toan tong hop bao cao thue"] * 8))
    )
    (cv_dir / "b.txt").write_text(
        "Lập trình viên Python " * 10,
        encoding="utf-8",
    )
    labels_file = tmp_path / "labels.csv"
    write_labels(labels_file, [
        "Nguyen Van A.pdf,accountant",
        "b.txt,INFORMATION-TECHNOLOGY",
    ])

    records, problems = dataset.build_vi_records(cv_dir, labels_file)

    assert problems == []
    assert [record["id"] for record in records] == ["vi-001", "vi-002"]
    assert records[0]["label"] == "ACCOUNTANT"
    assert "Ke toan" in records[0]["text"]
    # Tên file chứa họ tên không được lọt vào bản ghi.
    assert all("Nguyen Van A" not in str(record) for record in records)


def test_build_vi_records_reports_problems(tmp_path):
    cv_dir = tmp_path / "cvs"
    cv_dir.mkdir()
    (cv_dir / "short.txt").write_text("quá ngắn", encoding="utf-8")
    (cv_dir / "cv.docx").write_bytes(b"fake")
    labels_file = tmp_path / "labels.csv"
    write_labels(labels_file, [
        "short.txt,HUMAN-RESOURCES",
        "missing.pdf,HUMAN-RESOURCES",
        "cv.docx,HUMAN-RESOURCES",
        "x.pdf,Astronaut",
        ",HUMAN-RESOURCES",
    ])

    records, problems = dataset.build_vi_records(cv_dir, labels_file)

    assert records == []
    assert len(problems) == 4
    assert any("Astronaut" in problem for problem in problems)
    assert any("missing.pdf" in problem for problem in problems)
    assert any("cv.docx" in problem for problem in problems)
    assert any("short.txt" in problem for problem in problems)


def test_read_vi_labels_rejects_wrong_columns(tmp_path):
    labels_file = tmp_path / "labels.csv"
    labels_file.write_text("name,industry\na.pdf,HR\n", encoding="utf-8")

    with pytest.raises(ValueError):
        dataset.read_vi_labels(labels_file)


# ---- Script chuẩn bị dữ liệu ----

def point_dataset_to(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(
        dataset,
        "RESUME_ATLAS_FILE",
        tmp_path / "raw" / "resume_atlas.csv",
    )
    monkeypatch.setattr(dataset, "TRAIN_FILE", tmp_path / "processed" / "train.csv")
    monkeypatch.setattr(dataset, "TEST_FILE", tmp_path / "processed" / "test.csv")
    monkeypatch.setattr(
        dataset,
        "SUMMARY_FILE",
        tmp_path / "processed" / "dataset_summary.json",
    )
    monkeypatch.setattr(dataset, "VI_CV_DIR", tmp_path / "private" / "cvs")
    monkeypatch.setattr(
        dataset,
        "VI_LABELS_FILE",
        tmp_path / "private" / "labels.csv",
    )
    monkeypatch.setattr(
        dataset,
        "VI_TEST_FILE",
        tmp_path / "private" / "vi_test.csv",
    )


def test_prepare_script_without_data_file(tmp_path, monkeypatch, capsys):
    from ml import prepare_data

    point_dataset_to(tmp_path, monkeypatch)

    assert prepare_data.main() == 1
    assert "resume_atlas.csv" in capsys.readouterr().out


def test_prepare_script_writes_all_outputs(tmp_path, monkeypatch):
    import json

    from ml import prepare_data

    point_dataset_to(tmp_path, monkeypatch)
    dataset.RESUME_ATLAS_FILE.parent.mkdir(parents=True)
    write_atlas_file(dataset.RESUME_ATLAS_FILE, [
        {"Category": record["label"], "Text": record["text"]}
        for record in make_records(
            ["HUMAN-RESOURCES", "FOOD-AND-BEVERAGES"],
            per_label=5,
        )
    ])

    assert prepare_data.main() == 0

    assert len(dataset.read_records(dataset.TRAIN_FILE)) == 8
    assert len(dataset.read_records(dataset.TEST_FILE)) == 2

    summary = json.loads(dataset.SUMMARY_FILE.read_text(encoding="utf-8"))
    assert summary["cleaning"]["kept"] == 10
    assert summary["test"]["by_label"] == {"FOOD-AND-BEVERAGES": 1, "HUMAN-RESOURCES": 1}
    assert summary["vietnamese_test"]["count"] == 0
    assert not dataset.VI_TEST_FILE.exists()


# ---- Đổi nhãn CV tiếng Việt ----

@pytest.mark.parametrize(
    ("old", "new", "manual"),
    [
        ("HR", "HUMAN-RESOURCES", False),
        ("teacher", "EDUCATION", False),
        ("FITNESS", "HEALTH-AND-FITNESS", False),
        ("ACCOUNTANT", "ACCOUNTANT", False),
        ("information technology", "INFORMATION-TECHNOLOGY", False),
        ("ENGINEERING", "ENGINEERING", True),
        ("BUSINESS-DEVELOPMENT", "BUSINESS-DEVELOPMENT", True),
    ],
)
def test_convert_label(old, new, manual):
    from ml import convert_vi_labels

    assert convert_vi_labels.convert_label(old) == (new, manual)


def test_convert_file_backs_up_and_reports_manual_rows(tmp_path):
    from ml import convert_vi_labels

    path = tmp_path / "labels.csv"
    write_labels(path, ["a.pdf,HR", "b.pdf,ENGINEERING", "c.pdf,SALES"])

    changed, manual = convert_vi_labels.convert_file(path)

    assert changed == 1
    assert manual == [("b.pdf", "ENGINEERING")]
    assert "a.pdf,HUMAN-RESOURCES" in path.read_text(encoding="utf-8")
    assert "b.pdf,ENGINEERING" in path.read_text(encoding="utf-8")
    legacy = (tmp_path / "labels.legacy.csv").read_text(encoding="utf-8")
    assert "a.pdf,HR" in legacy

    # Chạy lần hai không ghi đè bản sao lưu gốc.
    convert_vi_labels.convert_file(path)

    assert "a.pdf,HR" in (tmp_path / "labels.legacy.csv").read_text(
        encoding="utf-8"
    )
