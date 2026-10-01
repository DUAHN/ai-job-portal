"""Ghi kết quả huấn luyện ra tài liệu Markdown và CSV để đưa vào báo cáo.

Tài liệu chỉ chứa số liệu tổng hợp, không chứa nội dung CV nào.
"""

import csv
from pathlib import Path

from app.industry_labels import label_display_name
from ml.training import C_VALUES, Evaluation, TrainedModel


# Viết tắt ngắn để ma trận nhầm lẫn 43 cột vẫn đọc được.
LABEL_ABBREVIATIONS: dict[str, str] = {
    "ACCOUNTANT": "ACC",
    "ADVOCATE": "ADV",
    "AGRICULTURE": "AGR",
    "APPAREL": "APP",
    "ARCHITECTURE": "ARC",
    "ARTS": "ART",
    "AUTOMOBILE": "AUT",
    "AVIATION": "AVI",
    "BANKING": "BNK",
    "BLOCKCHAIN": "BLK",
    "BPO": "BPO",
    "BUILDING-AND-CONSTRUCTION": "BLD",
    "BUSINESS-ANALYST": "BA",
    "CIVIL-ENGINEER": "CIV",
    "CONSULTANT": "CSL",
    "DATA-SCIENCE": "DS",
    "DATABASE": "DB",
    "DESIGNING": "DSG",
    "DEVOPS": "DVO",
    "DIGITAL-MEDIA": "DM",
    "DOTNET-DEVELOPER": "NET",
    "EDUCATION": "EDU",
    "ELECTRICAL-ENGINEERING": "ELE",
    "ETL-DEVELOPER": "ETL",
    "FINANCE": "FIN",
    "FOOD-AND-BEVERAGES": "FNB",
    "HEALTH-AND-FITNESS": "HF",
    "HUMAN-RESOURCES": "HR",
    "INFORMATION-TECHNOLOGY": "IT",
    "JAVA-DEVELOPER": "JAV",
    "MANAGEMENT": "MGT",
    "MECHANICAL-ENGINEER": "MEC",
    "NETWORK-SECURITY-ENGINEER": "SEC",
    "OPERATIONS-MANAGER": "OPS",
    "PMO": "PMO",
    "PUBLIC-RELATIONS": "PR",
    "PYTHON-DEVELOPER": "PY",
    "REACT-DEVELOPER": "RCT",
    "SALES": "SAL",
    "SAP-DEVELOPER": "SAP",
    "SQL-DEVELOPER": "SQL",
    "TESTING": "TST",
    "WEB-DESIGNING": "WEB",
}


def abbreviate(label: str) -> str:
    return LABEL_ABBREVIATIONS.get(label, label)


def percent(value: float) -> str:
    return f"{value * 100:.1f}%"


def score(value: float) -> str:
    return f"{value:.3f}"


# Bảng so sánh các cấu hình.
def comparison_table(
    models: list[TrainedModel],
    test_results: dict[str, Evaluation],
    vi_results: dict[str, Evaluation],
    deployed_name: str | None,
) -> list[str]:
    lines = [
        "| Cấu hình | C | Macro F1 (CV 5 phần) | Accuracy | Macro P | "
        "Macro R | Macro F1 | Top-2 | Nhóm cha đúng | Top-2 nhóm cha đúng | "
        "Accuracy CV Việt | Top-2 CV Việt | Top-2 nhóm cha CV Việt | "
        "Thời gian huấn luyện |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]

    for model in models:
        name = model.config.name
        test = test_results[name]
        vi = vi_results.get(name)
        mark = " (chọn)" if name == deployed_name else ""

        lines.append(
            f"| {model.config.description}{mark} "
            f"| {model.best_c:g} "
            f"| {score(model.cv_macro_f1)} "
            f"| {percent(test.accuracy)} "
            f"| {score(test.macro_precision)} "
            f"| {score(test.macro_recall)} "
            f"| {score(test.macro_f1)} "
            f"| {percent(test.top2_accuracy)} "
            f"| {percent(test.group_accuracy)} "
            f"| {percent(test.group_top2_accuracy)} "
            f"| {percent(vi.accuracy) if vi else '–'} "
            f"| {percent(vi.top2_accuracy) if vi else '–'} "
            f"| {percent(vi.group_top2_accuracy) if vi else '–'} "
            f"| {model.fit_seconds:.0f} giây |"
        )

    return lines


# Bảng precision, recall, F1 của từng ngành.
def per_label_table(evaluation: Evaluation) -> list[str]:
    lines = [
        "| Ngành | Tên tiếng Việt | Precision | Recall | F1 | Số CV |",
        "|---|---|---:|---:|---:|---:|",
    ]

    for label in evaluation.labels:
        values = evaluation.per_label[label]
        lines.append(
            f"| {label} | {label_display_name(label)} "
            f"| {score(values['precision'])} "
            f"| {score(values['recall'])} "
            f"| {score(values['f1'])} "
            f"| {values['support']} |"
        )

    return lines


# Ma trận nhầm lẫn: hàng là nhãn thật, cột là nhãn dự đoán.
def confusion_table(evaluation: Evaluation) -> list[str]:
    short = [abbreviate(label) for label in evaluation.labels]
    lines = [
        "| Thật \\ Đoán | " + " | ".join(short) + " |",
        "|---|" + "---:|" * len(short),
    ]

    for label, row in zip(short, evaluation.confusion):
        cells = [str(value) if value else "·" for value in row]
        lines.append(f"| **{label}** | " + " | ".join(cells) + " |")

    return lines


# Các cặp nhầm lẫn thường gặp nhất.
def mistakes_table(evaluation: Evaluation, limit: int = 10) -> list[str]:
    if not evaluation.mistakes:
        return ["Không có CV nào bị đoán sai."]

    lines = [
        "| Nhãn thật | Mô hình đoán | Số CV |",
        "|---|---|---:|",
    ]

    for truth, guess, count in evaluation.mistakes[:limit]:
        lines.append(f"| {truth} | {guess} | {count} |")

    return lines


# Bảng phân tích ngưỡng độ tin cậy.
def confidence_section(evaluation: Evaluation) -> list[str]:
    lines = [
        "| Ngưỡng | Tỉ lệ CV đạt ngưỡng | Số CV | Top-1 trong nhóm | "
        "Top-2 trong nhóm |",
        "|---:|---:|---:|---:|---:|",
    ]

    for row in evaluation.confidence:
        lines.append(
            f"| {row['threshold']:.1f} "
            f"| {percent(row['coverage'])} "
            f"| {row['count']} "
            f"| {percent(row['top1_accuracy'])} "
            f"| {percent(row['top2_accuracy'])} |"
        )

    return lines


# Bảng thống kê dữ liệu lấy từ dataset_summary.json.
def dataset_table(summary: dict) -> list[str]:
    if not summary:
        return ["Chưa có file `data/processed/dataset_summary.json`."]

    cleaning = summary.get("cleaning", {})
    vi = summary.get("vietnamese_test", {})

    return [
        "| Mục | Số lượng |",
        "|---|---:|",
        f"| Tổng số dòng trong resume_atlas.csv | {cleaning.get('total', 0)} |",
        f"| Loại vì nhãn lạ | {cleaning.get('unknown_label', 0)} |",
        f"| Loại vì quá ngắn (dưới {summary.get('min_words', 30)} từ) "
        f"| {cleaning.get('too_short', 0)} |",
        f"| Loại vì trùng nội dung | {cleaning.get('duplicate', 0)} |",
        f"| Loại vì gần trùng (cùng phần đầu) | {cleaning.get('near_duplicate', 0)} |",
        f"| Loại vì bị gán nhiều nhãn khác nhau | {cleaning.get('conflicting_label', 0)} |",
        f"| Tập huấn luyện | {summary.get('train', {}).get('count', 0)} |",
        f"| Tập kiểm thử ResumeAtlas | {summary.get('test', {}).get('count', 0)} |",
        f"| Tập kiểm thử CV tiếng Việt | {vi.get('count', 0)} |",
    ]


# Ghi toàn bộ tài liệu kết quả.
def write_markdown_report(
    path: Path,
    summary: dict,
    models: list[TrainedModel],
    test_results: dict[str, Evaluation],
    vi_results: dict[str, Evaluation],
    deployed: TrainedModel | None,
    embedding_model: str | None,
    environment: dict[str, str],
) -> None:
    deployed_name = deployed.config.name if deployed else None

    lines = [
        "# Kết quả huấn luyện mô hình phân loại nhóm ngành",
        "",
        "File này do script `backend/ml/train.py` tự tạo. Không sửa tay; chạy "
        "lại script để cập nhật.",
        "",
        f"- Ngày chạy: {environment.get('trained_at', '')}",
        f"- Mô hình embedding: `{embedding_model or 'không dùng được'}`",
        f"- Python {environment.get('python', '')}, "
        f"scikit-learn {environment.get('sklearn', '')}",
        "- Hạt giống ngẫu nhiên: 42. Hệ số C chọn trong "
        + "{" + ", ".join(f"{value:g}" for value in C_VALUES) + "}"
        + " bằng kiểm định chéo 5 phần trên tập huấn luyện, theo macro F1.",
        "",
        "## 1. Dữ liệu",
        "",
        *dataset_table(summary),
        "",
        "## 2. So sánh các cấu hình",
        "",
        "Accuracy, Macro P/R/F1 và Top-2 đo trên tập kiểm thử ResumeAtlas. "
        "Top-2 là tỉ lệ CV có nhãn đúng nằm trong hai ngành mô hình cho "
        "điểm cao nhất. Vì nhiều nhãn rất gần nhau (Java, .NET, SQL...), "
        "các cột nhóm cha đo theo nhóm của nhãn (xem `app/industry_labels.py`): "
        "Top-2 nhóm cha là điều kiện thực sự của bộ lọc tin tuyển dụng.",
        "",
        *comparison_table(models, test_results, vi_results, deployed_name),
        "",
    ]

    if deployed:
        test = test_results[deployed.config.name]
        lines += [
            "## 3. Mô hình đưa vào hệ thống",
            "",
            f"Chọn **{deployed.config.description}** vì có macro F1 kiểm định "
            "chéo cao nhất trong hai cấu hình dùng embedding. Hai cấu hình TF-IDF "
            "chỉ dùng làm mốc so sánh: từ vựng của chúng học từ CV tiếng Anh "
            "nên không phù hợp với CV tiếng Việt mà hệ thống nhận vào (xem "
            "hai cột CV Việt ở bảng trên).",
            "",
            "File mô hình: `backend/models/industry_classifier.joblib`.",
            "",
            "## 4. Chỉ số từng ngành trên tập kiểm thử ResumeAtlas",
            "",
            *per_label_table(test),
            "",
            "## 5. Ma trận nhầm lẫn trên tập kiểm thử ResumeAtlas",
            "",
            "Hàng là ngành thật, cột là ngành mô hình dự đoán. Bản đầy đủ tên "
            "ngành ở file `docs/industry-classification-confusion.csv`.",
            "",
            *confusion_table(test),
            "",
            "### Các cặp nhầm lẫn nhiều nhất",
            "",
            *mistakes_table(test),
            "",
            "## 6. Ngưỡng độ tin cậy",
            "",
            "Độ tin cậy là xác suất cao nhất mô hình gán cho một ngành. Bảng "
            "cho biết nếu chỉ tin kết quả khi độ tin cậy đạt ngưỡng thì dùng "
            "được cho bao nhiêu CV và đúng tới đâu. Hệ thống dựa vào bảng này "
            "để quyết định khi nào lọc tin tuyển dụng theo ngành.",
            "",
            "### Tập kiểm thử ResumeAtlas",
            "",
            *confidence_section(test),
            "",
        ]

        vi = vi_results.get(deployed.config.name)

        if vi:
            lines += [
                "### Tập CV tiếng Việt",
                "",
                *confidence_section(vi),
                "",
                "## 7. Kết quả trên CV tiếng Việt",
                "",
                f"- Số CV: {vi.count}",
                f"- Accuracy: {percent(vi.accuracy)}",
                f"- Top-2 accuracy: {percent(vi.top2_accuracy)}",
                f"- Nhóm cha đúng: {percent(vi.group_accuracy)}",
                f"- Top-2 nhóm cha đúng: {percent(vi.group_top2_accuracy)}",
                f"- Macro F1: {score(vi.macro_f1)}",
                "",
                "Tập này nhỏ nên chỉ số dao động mạnh, chỉ dùng để đánh giá "
                "khả năng dùng mô hình học từ CV tiếng Anh cho CV tiếng Việt.",
                "",
                "### Các cặp nhầm lẫn",
                "",
                *mistakes_table(vi),
                "",
            ]
    else:
        lines += [
            "## 3. Mô hình đưa vào hệ thống",
            "",
            "Chưa chọn được mô hình vì mô hình embedding không dùng được khi "
            "chạy script.",
            "",
        ]

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


# Ghi ma trận nhầm lẫn ra CSV để vẽ biểu đồ trong Excel hoặc Word.
def write_confusion_csv(path: Path, evaluation: Evaluation) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["Thật \\ Đoán", *evaluation.labels])

        for label, row in zip(evaluation.labels, evaluation.confusion):
            writer.writerow([label, *row])
