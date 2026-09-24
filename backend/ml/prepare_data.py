"""Chuẩn bị dữ liệu cho mô hình phân loại nhóm ngành.

Chạy từ thư mục backend:

    .venv\\Scripts\\python.exe -m ml.prepare_data

Kết quả:
  data/processed/train.csv              tập huấn luyện (80%)
  data/processed/test.csv               tập kiểm thử (20%)
  data/processed/dataset_summary.json   số liệu thống kê cho báo cáo
  data/private/vi_test.csv              tập kiểm thử CV tiếng Việt, nếu có
"""

import json
import sys

from ml import dataset


# In bảng số CV từng ngành của tập huấn luyện và tập kiểm thử.
def print_label_table(
    train_counts: dict[str, int],
    test_counts: dict[str, int],
) -> None:
    print(f"\n{'Ngành':<24}{'Train':>8}{'Test':>8}")

    for label in sorted(set(train_counts) | set(test_counts)):
        print(
            f"{label:<24}"
            f"{train_counts.get(label, 0):>8}"
            f"{test_counts.get(label, 0):>8}"
        )

    print(
        f"{'TỔNG':<24}"
        f"{sum(train_counts.values()):>8}"
        f"{sum(test_counts.values()):>8}"
    )


# Chuẩn bị tập CV tiếng Việt nếu người dùng đã đặt dữ liệu vào data/private.
def prepare_vi_set() -> dict[str, object]:
    if not dataset.VI_LABELS_FILE.is_file():
        print(
            "\nChưa có data/private/labels.csv, bỏ qua tập CV tiếng Việt."
        )
        return {"count": 0, "by_label": {}}

    records, problems = dataset.build_vi_records(
        dataset.VI_CV_DIR,
        dataset.VI_LABELS_FILE,
    )

    for problem in problems:
        print(f"  Bỏ qua: {problem}")

    if records:
        dataset.write_records(dataset.VI_TEST_FILE, records)

    counts = dataset.count_by_label(records)

    print(f"\nCV tiếng Việt dùng được: {len(records)}")

    for label, count in counts.items():
        print(f"  {label:<24}{count:>4}")

    return {"count": len(records), "by_label": counts}


def main() -> int:
    if not dataset.KAGGLE_FILE.is_file():
        print(
            "Không tìm thấy data/raw/Resume.csv.\n"
            "Hãy tải bộ Resume Dataset trên Kaggle, giải nén rồi chép file "
            "Resume.csv vào backend/data/raw/."
        )
        return 1

    print("Đang đọc data/raw/Resume.csv ...")

    try:
        rows = dataset.read_kaggle_rows(dataset.KAGGLE_FILE)
    except ValueError as error:
        print(error)
        return 1

    records, stats = dataset.clean_kaggle_rows(rows)

    print(
        f"Tổng {stats['total']} dòng, giữ lại {stats['kept']}. "
        f"Loại: {stats['unknown_label']} nhãn lạ, "
        f"{stats['too_short']} quá ngắn, {stats['duplicate']} trùng lặp."
    )

    try:
        train, test = dataset.split_records(records)
    except ValueError as error:
        print(error)
        return 1

    dataset.write_records(dataset.TRAIN_FILE, train)
    dataset.write_records(dataset.TEST_FILE, test)

    train_counts = dataset.count_by_label(train)
    test_counts = dataset.count_by_label(test)

    print_label_table(train_counts, test_counts)

    vi_summary = prepare_vi_set()

    summary = {
        "source": "Kaggle Resume Dataset (Resume.csv)",
        "cleaning": stats,
        "min_words": dataset.MIN_WORDS,
        "test_size": dataset.TEST_SIZE,
        "random_seed": dataset.RANDOM_SEED,
        "train": {"count": len(train), "by_label": train_counts},
        "test": {"count": len(test), "by_label": test_counts},
        "vietnamese_test": vi_summary,
    }

    dataset.SUMMARY_FILE.parent.mkdir(parents=True, exist_ok=True)
    dataset.SUMMARY_FILE.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("\nĐã ghi data/processed/train.csv, test.csv, dataset_summary.json")

    return 0


if __name__ == "__main__":
    sys.exit(main())
