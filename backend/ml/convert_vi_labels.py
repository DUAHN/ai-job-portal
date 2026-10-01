r"""Đổi nhãn ngành cũ (24 ngành của bộ Kaggle cũ) trong data/private/labels.csv sang
43 nhãn của ResumeAtlas.

Chạy từ thư mục backend:

    .venv\Scripts\python.exe -m ml.convert_vi_labels

Nhãn có thể đổi chắc chắn thì được đổi tự động. Nhãn mới có nhiều lựa chọn
(ví dụ ENGINEERING có thể là Kỹ thuật điện, Kỹ sư cơ khí hay Kỹ sư dân dụng)
được giữ nguyên và in ra danh sách để bạn tự chọn. File gốc được sao lưu thành
labels.legacy.csv (không ghi đè nếu đã có).
"""

import csv
import shutil
import sys
from pathlib import Path

from app.industry_labels import INDUSTRY_LABELS, normalize_label
from ml import dataset


# Nhãn cũ -> nhãn mới tương ứng một đối một.
AUTOMATIC_MAP: dict[str, str] = {
    "CHEF": "FOOD-AND-BEVERAGES",
    "CONSTRUCTION": "BUILDING-AND-CONSTRUCTION",
    "DESIGNER": "DESIGNING",
    "FITNESS": "HEALTH-AND-FITNESS",
    "HEALTHCARE": "HEALTH-AND-FITNESS",
    "HR": "HUMAN-RESOURCES",
    "TEACHER": "EDUCATION",
}

# Nhãn cũ không có nhãn mới tương ứng duy nhất, cần người chọn.
MANUAL_CHOICES: dict[str, tuple[str, ...]] = {
    "ENGINEERING": (
        "ELECTRICAL-ENGINEERING",
        "MECHANICAL-ENGINEER",
        "CIVIL-ENGINEER",
    ),
    "BUSINESS-DEVELOPMENT": ("SALES", "BUSINESS-ANALYST", "MANAGEMENT"),
}


# Đổi một nhãn. Trả về (nhãn mới, cần người chọn hay không).
def convert_label(raw_label: str) -> tuple[str, bool]:
    key = raw_label.strip().upper().replace("_", "-").replace(" ", "-")

    if key in AUTOMATIC_MAP:
        return AUTOMATIC_MAP[key], False

    if key in MANUAL_CHOICES:
        return raw_label, True

    # Nhãn đã hợp lệ (cùng tên ở cả hai bộ, hoặc đã đổi từ trước) giữ nguyên.
    return (normalize_label(raw_label) or raw_label), False


# Đổi toàn bộ file nhãn. Trả về (số dòng đã đổi, các dòng cần chọn tay).
def convert_file(path: Path) -> tuple[int, list[tuple[str, str]]]:
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)

    if not {"file", "label"}.issubset(fieldnames):
        raise ValueError("File nhãn cần có hai cột: file,label")

    changed = 0
    manual: list[tuple[str, str]] = []

    for row in rows:
        old = (row.get("label") or "").strip()
        new, needs_choice = convert_label(old)

        if needs_choice:
            manual.append((row["file"], old))
        elif new != old:
            changed += 1

        row["label"] = new

    legacy = path.with_name("labels.legacy.csv")

    if not legacy.exists():
        shutil.copyfile(path, legacy)

    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    return changed, manual


def main() -> int:
    path = dataset.VI_LABELS_FILE

    if not path.is_file():
        print("Chưa có data/private/labels.csv, không có gì để đổi.")
        return 0

    try:
        changed, manual = convert_file(path)
    except ValueError as error:
        print(error)
        return 1

    print(f"Đã đổi {changed} dòng. Bản gốc lưu ở labels.legacy.csv.")

    if manual:
        print("\nCác CV sau cần bạn tự chọn nhãn mới trong labels.csv:")

        for file_name, old in manual:
            options = ", ".join(MANUAL_CHOICES[old.strip().upper()])
            print(f"  {file_name}: {old} -> chọn một trong: {options}")

        print(f"\nTất cả 43 nhãn hợp lệ: {', '.join(INDUSTRY_LABELS)}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
