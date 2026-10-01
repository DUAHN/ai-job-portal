"""Đọc, làm sạch và chia dữ liệu cho mô hình phân loại nhóm ngành.

Hai nguồn dữ liệu:

  ResumeAtlas data/raw/resume_atlas.csv, khoảng 13 nghìn CV tiếng Anh thuộc 43
              nhóm ngành (Hugging Face: ahmedheakl/resume-atlas), tải bằng
              ml/download_resume_atlas.py rồi chia thành tập huấn luyện và
              tập kiểm thử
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

RESUME_ATLAS_URL = (
    "https://huggingface.co/datasets/ahmedheakl/resume-atlas/resolve/main/train.csv"
)
RESUME_ATLAS_FILE = RAW_DIR / "resume_atlas.csv"
TRAIN_FILE = PROCESSED_DIR / "train.csv"
TEST_FILE = PROCESSED_DIR / "test.csv"
SUMMARY_FILE = PROCESSED_DIR / "dataset_summary.json"

VI_CV_DIR = PRIVATE_DIR / "cvs"
VI_LABELS_FILE = PRIVATE_DIR / "labels.csv"
VI_TEST_FILE = PRIVATE_DIR / "vi_test.csv"

# Cột văn bản và cột nhãn trong file của ResumeAtlas.
RESUME_ATLAS_TEXT_COLUMN = "Text"
RESUME_ATLAS_LABEL_COLUMN = "Category"

# Hai CV có cùng chừng này từ đầu tiên được coi là bản sao của nhau (cùng một
# CV bị sửa vài chữ ở cuối). Giữ cả hai sẽ làm tập kiểm thử lọt vào tập
# huấn luyện.
NEAR_DUPLICATE_WORDS = 50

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


# Một ô của file CSV có thể rất dài, vượt giới hạn mặc định của csv.
# Trên Windows giới hạn phải nằm trong kiểu long 32 bit.
def allow_large_csv_fields() -> None:
    csv.field_size_limit(min(sys.maxsize, 2**31 - 1))


# Đọc file CSV của ResumeAtlas thành danh sách dòng.
def read_resume_atlas_rows(path: Path) -> list[dict[str, str]]:
    allow_large_csv_fields()

    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        columns = set(reader.fieldnames or [])
        required = {RESUME_ATLAS_TEXT_COLUMN, RESUME_ATLAS_LABEL_COLUMN}

        if not required.issubset(columns):
            raise ValueError(
                "File không đúng định dạng ResumeAtlas, cần có các cột "
                f"{sorted(required)}, file đang có {sorted(columns)}"
            )

        return list(reader)


# Gom các bản ghi theo khóa. Nhóm có cùng nhãn thì giữ bản đầu tiên; nhóm có
# nhãn khác nhau là dữ liệu mâu thuẫn nên bỏ hết. Trả về (bản ghi giữ lại, số
# bản sao bị bỏ, số bản ghi mâu thuẫn bị bỏ).
def drop_repeated(
    records: list[dict[str, str]],
    key_of,
) -> tuple[list[dict[str, str]], int, int]:
    groups: dict[str, list[dict[str, str]]] = {}

    for record in records:
        groups.setdefault(key_of(record["text"]), []).append(record)

    kept_ids: set[int] = set()
    duplicates = 0
    conflicts = 0

    for group in groups.values():
        if len({record["label"] for record in group}) > 1:
            conflicts += len(group)
            continue

        kept_ids.add(id(group[0]))
        duplicates += len(group) - 1

    kept = [record for record in records if id(record) in kept_ids]

    return kept, duplicates, conflicts


# Làm sạch dữ liệu ResumeAtlas: bỏ nhãn lạ, CV quá ngắn, CV trùng nội dung, CV
# gần trùng (cùng phần đầu) và CV bị gán nhiều nhãn khác nhau.
# Trả về (danh sách bản ghi, thống kê số dòng bị loại theo từng lý do).
def clean_resume_atlas_rows(
    rows: list[dict[str, str]],
) -> tuple[list[dict[str, str]], dict[str, int]]:
    records: list[dict[str, str]] = []
    stats = Counter(
        total=len(rows),
        unknown_label=0,
        too_short=0,
        duplicate=0,
        near_duplicate=0,
        conflicting_label=0,
    )

    for index, row in enumerate(rows, start=1):
        label = normalize_label(row.get(RESUME_ATLAS_LABEL_COLUMN))

        if label is None:
            stats["unknown_label"] += 1
            continue

        text = clean_classifier_text(row.get(RESUME_ATLAS_TEXT_COLUMN))

        if count_words(text) < MIN_WORDS:
            stats["too_short"] += 1
            continue

        records.append({"id": f"atlas-{index:05d}", "label": label, "text": text})

    # So trùng không phân biệt hoa thường.
    records, duplicate, conflict = drop_repeated(
        records,
        lambda text: text.lower(),
    )
    stats["duplicate"] += duplicate
    stats["conflicting_label"] += conflict

    records, near, conflict = drop_repeated(
        records,
        lambda text: " ".join(text.lower().split()[:NEAR_DUPLICATE_WORDS]),
    )
    stats["near_duplicate"] += near
    stats["conflicting_label"] += conflict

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
                    "danh sách 43 ngành"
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
