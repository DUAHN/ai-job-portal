"""Đo hai tham số của bộ lọc theo xác suất cộng dồn cho CV chưa rõ ngành.

CV có độ tin cậy dưới INDUSTRY_FILTER_MIN_CONFIDENCE được lọc bằng cách lấy các
ngành cao nhất cho tới khi tổng xác suất đạt INDUSTRY_FILTER_CUMULATIVE_PROB, tối
đa INDUSTRY_FILTER_MAX_LABELS ngành (app/industry_filter.py). Script này thử nhiều
cặp giá trị trên tập kiểm thử chưa từng dùng để huấn luyện (ResumeAtlas và CV
tiếng Việt tự thu) với mô hình đang đưa vào hệ thống, để chọn hai giá trị bằng
số liệu.

Với mỗi cặp, tính trên các CV chưa rõ ngành:

  Được lọc          tỉ lệ CV mà tổng xác suất đạt mức, tức bộ lọc thật sự chạy
  Giữ đúng ngành    trong các CV được lọc, tỉ lệ CV có ngành đúng nằm trong tập
                    ngành giữ lại (mở rộng theo nhóm cha như bộ lọc thật). Ngành
                    đúng bị loại nghĩa là mọi tin đúng ngành bị bỏ oan
  Giữ đúng chung    tính cả CV không được lọc (không lọc thì luôn giữ đúng)
  Phần nhãn giữ lại trung bình tỉ lệ nhãn ngành còn lại sau lọc, 100% nếu không
                    lọc. Càng thấp thì lọc càng mạnh, bỏ được nhiều tin khác ngành

Hai chỉ số cuối đi ngược nhau, nên cặp được đề xuất là cặp lọc mạnh nhất mà
"Giữ đúng chung" vẫn đạt --min-retained (mặc định 0,95), tính trên CV tiếng Anh
(nhiều CV hơn); nhóm CV tiếng Việt chỉ để đối chiếu. Đây là đo trên ngành của CV,
chưa phải trên tin tuyển dụng thật.

Cách chạy, tại thư mục backend, sau khi đã chạy ml.prepare_data và ml.train:

    .venv\\Scripts\\python.exe -m ml.evaluate_cumulative_filter

Kết quả ghi ra docs/cumulative-filter-results.md (chỉ có số liệu).
Lưu ý: tối đa trên 5 ngành cần tăng TOP_LABEL_COUNT trong app/industry_classifier.py,
vì hệ thống chỉ lưu chừng đó ngành cho mỗi CV.
"""

import argparse
import sys
from datetime import datetime, timezone

import numpy as np

from app import config, industry_classifier, industry_features
from app.industry_filter import pick_labels
from app.industry_labels import expand_to_groups
from ml import dataset, train


REPORT_PATH = config.BACKEND_DIR.parent / "docs" / "cumulative-filter-results.md"

GROUP_EN = "en"
GROUP_VI = "vi"
GROUP_NAMES = {
    GROUP_EN: "CV tiếng Anh (ResumeAtlas, tập kiểm thử)",
    GROUP_VI: "CV tiếng Việt tự thu",
}

PROBABILITY_GRID = [0.6, 0.7, 0.8, 0.9]
MAX_LABELS_GRID = [3, 4, 5, 6, 8]

DEFAULT_MIN_RETAINED = 0.95


# Kết quả lọc của một CV: (được lọc, giữ đúng ngành, phần nhãn giữ lại).
# force_confident coi CV như CV rõ ngành (luôn lấy top_count ngành đầu), dùng làm mốc.
def simulate_cv(
    probabilities,
    classes: list[str],
    true_label: str,
    cumulative_prob: float,
    max_labels: int,
    top_count: int,
    force_confident: bool = False,
) -> tuple[bool, bool, float]:
    # Cùng cách làm tròn và sắp xếp với kết quả phân loại lưu trong database.
    top = industry_classifier.build_result(
        probabilities, classes, "eval", max(max_labels, top_count)
    )["top_labels"]
    chosen = pick_labels(top, force_confident, top_count, cumulative_prob, max_labels)

    if chosen is None:
        return False, True, 1.0

    kept = expand_to_groups(set(chosen))

    return True, true_label in kept, len(kept) / len(classes)


# Gộp kết quả của nhiều CV thành các chỉ số.
def summarize(outcomes: list[tuple[bool, bool, float]]) -> dict[str, float]:
    filtered = [item for item in outcomes if item[0]]
    retained_when_filtered = (
        sum(1 for item in filtered if item[1]) / len(filtered) if filtered else 1.0
    )

    return {
        "cv_count": len(outcomes),
        "filtered_share": len(filtered) / len(outcomes),
        "retained_when_filtered": retained_when_filtered,
        "retained_overall": sum(1 for item in outcomes if item[1]) / len(outcomes),
        "kept_share": sum(item[2] for item in outcomes) / len(outcomes),
    }


# Chỉ số số của CV chưa rõ ngành (độ tin cậy dưới ngưỡng) với một cặp tham số.
# None nếu không có CV nào chưa rõ ngành.
def evaluate_setting(
    matrix,
    classes: list[str],
    true_labels: list[str],
    cumulative_prob: float,
    max_labels: int,
    min_confidence: float,
    top_count: int,
    force_confident: bool = False,
) -> dict[str, float] | None:
    matrix = np.asarray(matrix)
    low = [
        index
        for index in range(len(true_labels))
        if matrix[index].max() < min_confidence
    ]

    if not low:
        return None

    outcomes = [
        simulate_cv(
            matrix[index],
            classes,
            true_labels[index],
            cumulative_prob,
            max_labels,
            top_count,
            force_confident,
        )
        for index in low
    ]

    return {
        "cumulative_prob": cumulative_prob,
        "max_labels": max_labels,
        **summarize(outcomes),
    }


# Cặp đề xuất: lọc mạnh nhất (phần nhãn giữ lại thấp nhất) mà vẫn giữ đúng ngành ở
# mức min_retained. Hòa thì chọn tổng xác suất thấp hơn rồi số ngành ít hơn. Không có
# cặp nào đạt mức thì lấy cặp giữ đúng ngành cao nhất.
def recommend(rows: list[dict[str, float]], min_retained: float) -> dict[str, float]:
    ok = [row for row in rows if row["retained_overall"] >= min_retained]

    if not ok:
        return max(rows, key=lambda row: (row["retained_overall"], -row["kept_share"]))

    return min(
        ok,
        key=lambda row: (
            round(row["kept_share"], 4),
            row["cumulative_prob"],
            row["max_labels"],
        ),
    )


# Chỉ số của mọi cặp tham số trên một nhóm CV, kèm mốc "luôn lọc top ngành".
def evaluate_group(
    matrix,
    classes: list[str],
    true_labels: list[str],
    min_confidence: float,
    top_count: int,
    min_retained: float,
) -> dict[str, object] | None:
    rows = [
        evaluate_setting(
            matrix, classes, true_labels, prob, max_labels, min_confidence, top_count
        )
        for prob in PROBABILITY_GRID
        for max_labels in MAX_LABELS_GRID
    ]
    rows = [row for row in rows if row is not None]

    if not rows:
        return None

    return {
        "rows": rows,
        "recommended": recommend(rows, min_retained),
        "top_only": evaluate_setting(
            matrix, classes, true_labels, 0.0, top_count,
            min_confidence, top_count, force_confident=True,
        ),
        "total": len(true_labels),
    }


# ---- Báo cáo ----


def percent(value: float) -> str:
    return f"{value * 100:.1f}%"


def setting_table(
    rows: list[dict[str, float]],
    chosen: dict[str, float] | None = None,
) -> list[str]:
    lines = [
        "| Xác suất cộng dồn | Tối đa ngành | Được lọc | Giữ đúng ngành (khi lọc) | Giữ đúng chung | Phần nhãn giữ lại |",
        "|---:|---:|---:|---:|---:|---:|",
    ]

    for row in rows:
        mark = " (đề xuất)" if chosen is not None and row is chosen else ""
        lines.append(
            f"| {row['cumulative_prob']:.1f}{mark} | {row['max_labels']} | {percent(row['filtered_share'])} "
            f"| {percent(row['retained_when_filtered'])} | {percent(row['retained_overall'])} "
            f"| {percent(row['kept_share'])} |"
        )

    return lines


def build_report(meta: dict[str, object], groups: dict[str, dict[str, object]]) -> str:
    lines = [
        "# Bộ lọc theo xác suất cộng dồn cho CV chưa rõ ngành",
        "",
        "Tài liệu do `ml/evaluate_cumulative_filter.py` tạo ra, chỉ gồm số liệu, không có nội dung CV.",
        "",
        f"- Thời điểm chạy: {meta['created_at']}",
        f"- Mô hình ngành: `{meta['model_name']}`",
        f"- Ngưỡng CV rõ ngành: {meta['min_confidence']}; CV rõ ngành lấy {meta['top_count']} ngành đầu",
        f"- Yêu cầu giữ đúng ngành chung tối thiểu: {percent(meta['min_retained'])}",
        "- Đo trên ngành của CV (ngành đúng có nằm trong tập ngành giữ lại không), chưa đo trên tin tuyển dụng thật.",
        "",
        "Cách đọc: **Giữ đúng chung** là xác suất tin đúng ngành không bị loại oan (không lọc cũng tính là giữ). "
        "**Phần nhãn giữ lại** càng thấp thì lọc càng mạnh. Tính trên các CV có độ tin cậy dưới ngưỡng.",
    ]

    for group, data in groups.items():
        top_only = data["top_only"]
        lines += [
            "",
            f"## {GROUP_NAMES[group]}",
            "",
            f"{data['rows'][0]['cv_count']} CV chưa rõ ngành trên tổng {data['total']} CV.",
            "",
            "Mốc so sánh:",
            "",
            "| Cách | Được lọc | Giữ đúng chung | Phần nhãn giữ lại |",
            "|---|---:|---:|---:|",
            "| Không lọc (như trước khi có quy tắc này) | 0.0% | 100.0% | 100.0% |",
            f"| Luôn lọc bằng {meta['top_count']} ngành đầu | 100.0% | {percent(top_only['retained_overall'])} "
            f"| {percent(top_only['kept_share'])} |",
            "",
            "Các cặp tham số:",
            "",
            *setting_table(data["rows"], data["recommended"]),
        ]

    primary = groups.get(GROUP_EN) or next(iter(groups.values()))
    best = primary["recommended"]
    lines += [
        "",
        "## Đề xuất",
        "",
        f"Cặp **{best['cumulative_prob']:.1f} và tối đa {best['max_labels']} ngành** "
        f"lọc {percent(best['filtered_share'])} CV chưa rõ ngành, giữ đúng ngành {percent(best['retained_overall'])} "
        f"và chỉ giữ lại {percent(best['kept_share'])} nhãn ngành (nhóm đầu tiên của báo cáo).",
    ]

    if best["max_labels"] > 5:
        lines.append(
            "Cặp này cần tối đa trên 5 ngành, nên phải tăng `TOP_LABEL_COUNT` trong "
            "`app/industry_classifier.py` rồi phân loại lại các CV đã có."
        )

    lines += [
        "",
        "Đặt bằng biến môi trường `INDUSTRY_FILTER_CUMULATIVE_PROB` và `INDUSTRY_FILTER_MAX_LABELS` "
        "(hoặc sửa mặc định trong `app/config.py`).",
        "",
        "## Giới hạn",
        "",
        "- Tập CV tiếng Việt nhỏ nên các tỉ lệ dao động mạnh; chỉ dùng để đối chiếu.",
        "- Ngành đúng là nhãn của CV, còn bộ lọc thật so với ngành của tin do mô hình nhóm nghề đoán, "
        "nên tỉ lệ giữ đúng ngành thực tế có thể thấp hơn.",
    ]

    return "\n".join(lines) + "\n"


# ---- Chạy ----


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Đo tham số bộ lọc xác suất cộng dồn.")
    parser.add_argument(
        "--min-retained",
        type=float,
        default=DEFAULT_MIN_RETAINED,
        help="Tỉ lệ giữ đúng ngành chung tối thiểu khi chọn cặp đề xuất (mặc định 0.95).",
    )
    parser.add_argument("--no-vi", action="store_true", help="Không dùng CV tiếng Việt tự thu.")

    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    if not dataset.TEST_FILE.is_file():
        print(f"Chưa có {dataset.TEST_FILE}. Chạy trước: .venv\\Scripts\\python.exe -m ml.prepare_data")
        return 1

    classifier = industry_classifier.load_classifier()

    if classifier is None:
        print("Chưa có mô hình ngành dùng được. Chạy trước: .venv\\Scripts\\python.exe -m ml.train")
        return 1

    embedding_name = industry_features.get_embedding_model_name()
    sources = [(GROUP_EN, dataset.read_records(dataset.TEST_FILE), train.TEST_CACHE)]

    if not args.no_vi and dataset.VI_TEST_FILE.is_file():
        sources.append((GROUP_VI, dataset.read_records(dataset.VI_TEST_FILE), train.VI_CACHE))

    classes = [str(label) for label in classifier.pipeline.classes_]
    groups: dict[str, dict[str, object]] = {}

    for group, records, cache_path in sources:
        vectors = train.load_or_embed(records, cache_path, embedding_name, GROUP_NAMES[group])

        if vectors is None:
            print("Sinh vector thất bại.")
            return 1

        result = evaluate_group(
            classifier.pipeline.predict_proba(vectors),
            classes,
            [record["label"] for record in records],
            config.INDUSTRY_FILTER_MIN_CONFIDENCE,
            config.INDUSTRY_FILTER_TOP_LABELS,
            args.min_retained,
        )

        if result is None:
            print(f"{GROUP_NAMES[group]}: không có CV nào dưới ngưỡng tin cậy, bỏ qua.")
            continue

        groups[group] = result

    if not groups:
        print("Không có nhóm CV nào đo được.")
        return 1

    meta = {
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "model_name": classifier.name,
        "min_confidence": config.INDUSTRY_FILTER_MIN_CONFIDENCE,
        "top_count": config.INDUSTRY_FILTER_TOP_LABELS,
        "min_retained": args.min_retained,
    }
    REPORT_PATH.write_text(build_report(meta, groups), encoding="utf-8")

    for group, data in groups.items():
        best = data["recommended"]
        print(
            f"{GROUP_NAMES[group]}: đề xuất xác suất {best['cumulative_prob']:.1f}, tối đa {best['max_labels']} ngành "
            f"(được lọc {percent(best['filtered_share'])}, giữ đúng ngành {percent(best['retained_overall'])}, "
            f"giữ lại {percent(best['kept_share'])} nhãn)."
        )

    print(f"Báo cáo: {REPORT_PATH}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
