"""Đọc, làm sạch và chia dữ liệu cho mô hình phân loại nhóm ngành.

Hai nguồn dữ liệu:

  Kaggle      data/raw/Resume.csv, khoảng 2400 CV tiếng Anh đã gán nhãn,
              chia thành tập huấn luyện và tập kiểm thử
  CV Việt     data/private/cvs/ và data/private/labels.csv, CV tự thu,
              chỉ dùng để kiểm thử, không bao giờ đưa vào huấn luyện

Toàn bộ thư mục data/ đã được .gitignore bỏ qua, chỉ trừ file hướng dẫn.
"""

import csv
import sys
from collections import Counter
from pathlib import Path

from app.cv_text import STATUS_COMPLETED, extract_text_from_pdf
from app.industry_labels import INDUSTRY_LABELS, normalize_label
from app.industry_text import clean_classifier_text, count_words


BACKEND_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BACKEND_DIR / "data"

RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
PRIVATE_DIR = DATA_DIR / "private"

KAGGLE_FILE = RAW_DIR / "Resume.csv"
TRAIN_FILE = PROCESSED_DIR / "train.csv"
TEST_FILE = PROCESSED_DIR / "test.csv"
SUMMARY_FILE = PROCESSED_DIR / "dataset_summary.json"

VI_CV_DIR = PRIVATE_DIR / "cvs"
VI_LABELS_FILE = PRIVATE_DIR / "labels.csv"
VI_TEST_FILE = PRIVATE_DIR / "vi_test.csv"

# Cột văn bản và cột nhãn trong file của Kaggle.
KAGGLE_TEXT_COLUMN = "Resume_str"
KAGGLE_LABEL_COLUMN = "Category"
KAGGLE_ID_COLUMN = "ID"

# CV ngắn hơn mức này gần như không có nội dung, bị loại khỏi dữ liệu.
MIN_WORDS = 30

# Tỉ lệ tập kiểm thử và hạt giống ngẫu nhiên cố định để chia lại vẫn ra
# đúng kết quả cũ.
TEST_SIZE = 0.2
RANDOM_SEED = 42

# Các cột của file dữ liệu đã xử lý.
RECORD_COLUMNS = ("id", "label", "text")

# Loại file CV tiếng Việt được chấp nhận.
VI_ALLOWED_SUFFIXES = {".pdf", ".txt"}


# Một ô của file Kaggle có thể rất dài, vượt giới hạn mặc định của csv.
# Trên Windows giới hạn phải nằm trong kiểu long 32 bit.
def allow_large_csv_fields() -> None:
    csv.field_size_limit(min(sys.maxsize, 2**31 - 1))


# Đọc file Resume.csv của Kaggle thành danh sách dòng.
def read_kaggle_rows(path: Path) -> list[dict[str, str]]:
    allow_large_csv_fields()

    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        columns = set(reader.fieldnames or [])
        required = {KAGGLE_TEXT_COLUMN, KAGGLE_LABEL_COLUMN}

        if not required.issubset(columns):
            raise ValueError(
                "File không đúng định dạng Resume.csv của Kaggle, cần có "
                f"các cột {sorted(required)}, file đang có {sorted(columns)}"
            )

        return list(reader)


# Làm sạch dữ liệu Kaggle: bỏ nhãn lạ, CV quá ngắn và CV trùng nội dung.
# Trả về (danh sách bản ghi, thống kê số dòng bị loại theo từng lý do).
def clean_kaggle_rows(
    rows: list[dict[str, str]],
) -> tuple[list[dict[str, str]], dict[str, int]]:
    records: list[dict[str, str]] = []
    seen_texts: set[str] = set()
    stats = Counter(
        total=len(rows),
        unknown_label=0,
        too_short=0,
        duplicate=0,
    )

    for index, row in enumerate(rows, start=1):
        label = normalize_label(row.get(KAGGLE_LABEL_COLUMN))

        if label is None:
            stats["unknown_label"] += 1
            continue

        text = clean_classifier_text(row.get(KAGGLE_TEXT_COLUMN))

        if count_words(text) < MIN_WORDS:
            stats["too_short"] += 1
            continue

        # So trùng không phân biệt hoa thường.
        key = text.lower()

        if key in seen_texts:
            stats["duplicate"] += 1
            continue

        seen_texts.add(key)

        record_id = (row.get(KAGGLE_ID_COLUMN) or "").strip()

        records.append({
            "id": record_id or f"row-{index}",
            "label": label,
            "text": text,
        })

    stats["kept"] = len(records)

    return records, dict(stats)


# Chia dữ liệu thành tập huấn luyện và tập kiểm thử, giữ tỉ lệ từng ngành.
def split_records(
    records: list[dict[str, str]],
    test_size: float = TEST_SIZE,
    seed: int = RANDOM_SEED,
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    from sklearn.model_selection import train_test_split

    counts = count_by_label(records)
    too_small = [label for label, count in counts.items() if count < 2]

    if too_small:
        raise ValueError(
            "Mỗi ngành cần ít nhất 2 CV để chia tập, các ngành thiếu: "
            + ", ".join(too_small)
        )

    labels = [record["label"] for record in records]

    train, test = train_test_split(
        records,
        test_size=test_size,
        random_state=seed,
        stratify=labels,
    )

    return list(train), list(test)


# Số CV của từng ngành, sắp theo tên nhãn.
def count_by_label(records: list[dict[str, str]]) -> dict[str, int]:
    counts = Counter(record["label"] for record in records)

    return {label: counts[label] for label in sorted(counts)}


# Ghi danh sách bản ghi ra file CSV có ba cột id, label, text.
def write_records(path: Path, records: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=RECORD_COLUMNS)
        writer.writeheader()

        for record in records:
            writer.writerow({column: record[column] for column in RECORD_COLUMNS})


# Đọc lại file CSV do write_records tạo ra.
def read_records(path: Path) -> list[dict[str, str]]:
    allow_large_csv_fields()

    with path.open(encoding="utf-8", newline="") as file:
        return [
            {column: row[column] for column in RECORD_COLUMNS}
            for row in csv.DictReader(file)
        ]


# Đọc file nhãn của CV tiếng Việt, gồm hai cột: file và label.
# Trả về (tên file -> nhãn chuẩn, danh sách lỗi của các dòng không hợp lệ).
def read_vi_labels(path: Path) -> tuple[dict[str, str], list[str]]:
    labels: dict[str, str] = {}
    problems: list[str] = []

    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        if not {"file", "label"}.issubset(set(reader.fieldnames or [])):
            raise ValueError("File nhãn cần có hai cột: file,label")

        # Dòng 1 là tiêu đề nên dữ liệu bắt đầu từ dòng 2.
        for line_number, row in enumerate(reader, start=2):
            file_name = (row.get("file") or "").strip()
            raw_label = (row.get("label") or "").strip()

            if not file_name:
                continue

            label = normalize_label(raw_label)

            if label is None:
                problems.append(
                    f"Dòng {line_number}: nhãn '{raw_label}' không có trong "
                    "danh sách 24 ngành"
                )
                continue

            labels[file_name] = label

    return labels, problems


# Đọc văn bản của một file CV tiếng Việt, PDF hoặc TXT.
def read_vi_cv_text(path: Path) -> str:
    if path.suffix.lower() == ".txt":
        return path.read_text(encoding="utf-8", errors="ignore")

    text, status = extract_text_from_pdf(path.read_bytes())

    return text if status == STATUS_COMPLETED else ""


# Tạo tập kiểm thử từ CV tiếng Việt tự thu.
# Mã bản ghi được đánh số vi-001, vi-002... để tên file (thường chứa họ
# tên ứng viên) không xuất hiện trong kết quả.
def build_vi_records(
    cv_dir: Path,
    labels_file: Path,
) -> tuple[list[dict[str, str]], list[str]]:
    labels, problems = read_vi_labels(labels_file)
    records: list[dict[str, str]] = []

    for file_name, label in sorted(labels.items()):
        path = cv_dir / file_name

        if path.suffix.lower() not in VI_ALLOWED_SUFFIXES:
            problems.append(f"{file_name}: chỉ nhận file .pdf hoặc .txt")
            continue

        if not path.is_file():
            problems.append(f"{file_name}: không tìm thấy trong thư mục cvs")
            continue

        text = clean_classifier_text(read_vi_cv_text(path))

        if count_words(text) < MIN_WORDS:
            problems.append(
                f"{file_name}: đọc được quá ít chữ, có thể là PDF dạng ảnh"
            )
            continue

        records.append({
            "id": f"vi-{len(records) + 1:03d}",
            "label": label,
            "text": text,
        })

    return records, problems


# Các ngành trong danh sách chuẩn nhưng không có CV nào.
def missing_labels(records: list[dict[str, str]]) -> list[str]:
    present = {record["label"] for record in records}

    return [label for label in INDUSTRY_LABELS if label not in present]
