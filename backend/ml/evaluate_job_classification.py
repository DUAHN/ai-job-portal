"""Đánh giá mô hình phân loại nhóm ngành khi dùng cho tin tuyển dụng.

Mô hình được học từ CV (Kaggle Resume Dataset) nhưng hệ thống dùng chính mô
hình đó để đoán ngành của tin tuyển dụng trước khi lọc (app/industry_filter.py).
Script này đo xem mô hình đoán ngành của tin tuyển dụng đúng tới đâu.

Dữ liệu: bộ VietJobs (48.092 tin tuyển dụng tiếng Việt từ TopCV, năm 2025),
mỗi tin đã gán một trong 16 nhóm nghề. Tải về theo backend/data/README.md.

Vì 16 nhóm của VietJobs rộng hơn 24 ngành của mô hình, mỗi nhóm được ánh xạ
sang một tập ngành chấp nhận được (VIETJOBS_DOMAINS bên dưới). Một dự đoán
được tính là đúng nếu ngành dự đoán nằm trong tập đó. Ba nhóm không có ngành
tương ứng (Logistics, Ngôn ngữ và biên dịch, Nghề khác) bị loại khỏi đánh giá.

Chỉ số:

  Top-1 đúng   ngành có xác suất cao nhất nằm trong tập chấp nhận
  Top-2 đúng   một trong hai ngành cao nhất nằm trong tập chấp nhận; đây là
               chỉ số sát với cách bộ lọc so top-2 của tin với top-2 của CV

Cách chạy, tại thư mục backend:

  .venv\\Scripts\\python.exe -m ml.evaluate_job_classification
"""

import argparse
import csv
import json
import random
import sys
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

from app import config, industry_classifier
from app.industry_labels import label_display_name
from app.job_skills import build_job_text
from ml.dataset import allow_large_csv_fields


VIETJOBS_DIR = config.BACKEND_DIR / "data" / "raw" / "vietjobs"
OUTPUT_DIR = config.BACKEND_DIR / "data" / "job_eval"
RESULTS_PATH = OUTPUT_DIR / "results.json"
REPORT_PATH = config.BACKEND_DIR.parent / "docs" / "job-classification-results.md"

RANDOM_SEED = 42
DEFAULT_PER_DOMAIN = 100

# Số tin gửi cho mô hình mỗi lần, để in tiến độ và không giữ quá nhiều vector.
BATCH_SIZE = 64

REQUIRED_COLUMNS = ("job_title", "description", "requirements_text", "category")

# Nhóm nghề của VietJobs: (mã, tên, từ khóa nhận diện, tập ngành chấp nhận).
# Cột category của VietJobs là chuỗi tiếng Việt nối bằng dấu gạch dưới, ví dụ
# "nông_nghiệp_năng_lượng_môi_trường". Từ khóa được so ở dạng bỏ dấu và thử
# theo đúng thứ tự dưới đây, nên nhóm "Thiết kế, nghệ thuật, truyền thông báo
# chí" phải đứng trước nhóm "Marketing, truyền thông".
# Tập ngành rỗng nghĩa là không có ngành tương ứng, nhóm bị loại khỏi đánh giá.
VIETJOBS_DOMAINS = (
    ("it", "Công nghệ thông tin, kỹ thuật số",
     ("cong_nghe_thong_tin",), ("INFORMATION-TECHNOLOGY",)),
    ("electrical", "Điện, điện tử, viễn thông",
     ("dien_tu", "vien_thong"), ("ENGINEERING",)),
    ("design", "Thiết kế, nghệ thuật, giải trí, báo chí",
     ("thiet_ke", "nghe_thuat", "giai_tri", "bao_chi"), ("DESIGNER", "ARTS", "DIGITAL-MEDIA")),
    ("marketing", "Marketing, truyền thông, quảng cáo",
     ("marketing", "quang_cao", "truyen_thong"), ("DIGITAL-MEDIA", "PUBLIC-RELATIONS")),
    ("finance", "Tài chính, kế toán, ngân hàng, bảo hiểm",
     ("tai_chinh", "ke_toan", "ngan_hang", "bao_hiem"), ("FINANCE", "ACCOUNTANT", "BANKING")),
    ("sales", "Kinh doanh, bán hàng, chăm sóc khách hàng",
     ("kinh_doanh", "ban_hang", "khach_hang"), ("SALES", "BUSINESS-DEVELOPMENT", "BPO")),
    ("manufacturing", "Sản xuất, lao động phổ thông, cơ khí",
     ("san_xuat", "co_khi", "lao_dong"), ("ENGINEERING", "AUTOMOBILE", "APPAREL")),
    ("tourism", "Du lịch, nhà hàng khách sạn, dịch vụ",
     ("du_lich", "nha_hang", "khach_san"), ("CHEF", "AVIATION", "FITNESS")),
    ("hr_legal", "Nhân sự, hành chính, pháp lý, tư vấn",
     ("nhan_su", "hanh_chinh", "phap_ly", "phap_luat", "luat"), ("HR", "ADVOCATE", "CONSULTANT")),
    ("construction", "Xây dựng, kiến trúc, bất động sản",
     ("xay_dung", "kien_truc", "bat_dong_san"), ("CONSTRUCTION",)),
    ("education", "Giáo dục, đào tạo, nghiên cứu",
     ("giao_duc", "dao_tao"), ("TEACHER",)),
    ("healthcare", "Y tế, dược phẩm, công nghệ sinh học",
     ("y_te", "duoc_pham", "suc_khoe"), ("HEALTHCARE",)),
    ("agriculture", "Nông nghiệp, năng lượng, môi trường",
     ("nong_nghiep", "nang_luong", "moi_truong"), ("AGRICULTURE",)),
    ("logistics", "Logistics, vận tải, chuỗi cung ứng",
     ("logistics", "van_tai", "chuoi_cung_ung", "kho_van"), ()),
    ("languages", "Ngôn ngữ, biên phiên dịch",
     ("ngon_ngu", "bien_dich", "phien_dich"), ()),
    ("other", "Nghề khác",
     ("khac",), ()),
)

DOMAIN_NAMES = {code: name for code, name, _keys, _labels in VIETJOBS_DOMAINS}
DOMAIN_LABELS = {code: set(labels) for code, _name, _keys, labels in VIETJOBS_DOMAINS}


# ---- Ánh xạ nhóm nghề ----


# Bỏ dấu, viết thường, đổi khoảng trắng và gạch nối thành gạch dưới.
def normalize_category(category: str | None) -> str:
    text = (category or "").strip().lower().replace("đ", "d")
    text = "".join(
        character
        for character in unicodedata.normalize("NFD", text)
        if not unicodedata.combining(character)
    )

    for separator in (" ", "-", ",", "&", "/"):
        text = text.replace(separator, "_")

    while "__" in text:
        text = text.replace("__", "_")

    return text.strip("_")


# Mã nhóm nghề của một giá trị category, None nếu không nhận ra.
def map_category(category: str | None) -> str | None:
    key = f"_{normalize_category(category)}_"

    if key == "__":
        return None

    for code, _name, keywords, _labels in VIETJOBS_DOMAINS:
        if any(f"_{keyword}_" in key for keyword in keywords):
            return code

    return None


def is_evaluated(domain: str | None) -> bool:
    return bool(domain and DOMAIN_LABELS.get(domain))


# ---- Đọc dữ liệu ----


# File CSV của VietJobs trong thư mục đã tải về.
def find_vietjobs_file(directory: Path) -> Path | None:
    if directory.is_file():
        return directory

    if not directory.is_dir():
        return None

    files = sorted(directory.rglob("*.csv"))

    return files[0] if files else None


def read_vietjobs(path: Path) -> list[dict[str, str]]:
    allow_large_csv_fields()

    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        missing = set(REQUIRED_COLUMNS) - set(reader.fieldnames or [])

        if missing:
            raise ValueError(
                f"File không đúng định dạng VietJobs, thiếu các cột {sorted(missing)}"
            )

        return [
            {column: (row.get(column) or "") for column in REQUIRED_COLUMNS}
            for row in reader
        ]


# Gán mã nhóm cho từng tin, trả về (các tin đánh giá được, thống kê).
def prepare_rows(rows: list[dict[str, str]]) -> tuple[list[dict[str, str]], dict]:
    unknown: Counter = Counter()
    by_domain: Counter = Counter()
    kept: list[dict[str, str]] = []

    for row in rows:
        domain = map_category(row["category"])

        if domain is None:
            unknown[row["category"].strip() or "(trống)"] += 1
            continue

        by_domain[domain] += 1

        if is_evaluated(domain):
            kept.append({**row, "domain": domain})

    stats = {
        "total_rows": len(rows),
        "by_domain": dict(by_domain),
        "unknown_categories": dict(unknown.most_common()),
    }

    return kept, stats


# Lấy mẫu phân tầng: tối đa per_domain tin mỗi nhóm, hạt giống cố định.
def sample_rows(
    rows: list[dict[str, str]],
    per_domain: int | None,
    seed: int = RANDOM_SEED,
) -> list[dict[str, str]]:
    groups: dict[str, list[dict[str, str]]] = defaultdict(list)

    for row in rows:
        groups[row["domain"]].append(row)

    generator = random.Random(seed)
    sample: list[dict[str, str]] = []

    for domain in sorted(groups):
        items = list(groups[domain])

        if per_domain and len(items) > per_domain:
            items = generator.sample(items, per_domain)

        sample.extend(items)

    return sample


# ---- Chạy đánh giá ----


def job_text(row: dict[str, str]) -> str:
    return build_job_text(row["job_title"], row["description"], row["requirements_text"])


# Phân loại các tin theo lô và so với tập ngành chấp nhận của từng nhóm.
def evaluate(rows: list[dict[str, str]], log=print) -> list[dict[str, object]]:
    results: list[dict[str, object]] = []

    for start in range(0, len(rows), BATCH_SIZE):
        batch = rows[start:start + BATCH_SIZE]
        log(f"Phân loại tin {start + 1}–{start + len(batch)} / {len(rows)}")
        predictions = industry_classifier.classify_texts([job_text(row) for row in batch])

        for row, prediction in zip(batch, predictions):
            accepted = DOMAIN_LABELS[row["domain"]]

            if prediction is None:
                results.append({
                    "domain": row["domain"],
                    "classified": False,
                    "top1": None,
                    "confidence": None,
                    "top1_hit": False,
                    "top2_hit": False,
                })
                continue

            top_labels = [item["label"] for item in prediction["top_labels"]]
            results.append({
                "domain": row["domain"],
                "classified": True,
                "top1": prediction["label"],
                "confidence": prediction["confidence"],
                "top1_hit": prediction["label"] in accepted,
                "top2_hit": any(label in accepted for label in top_labels[:2]),
            })

    return results


def rate(count: int, total: int) -> float | None:
    return count / total if total else None


def summarize(results: list[dict[str, object]]) -> dict[str, object]:
    classified = [item for item in results if item["classified"]]
    confident = [item for item in classified if item["confidence"] >= config.INDUSTRY_FILTER_MIN_CONFIDENCE]
    per_domain = {}

    for code in DOMAIN_NAMES:
        group = [item for item in classified if item["domain"] == code]

        if not group:
            continue

        predicted = Counter(item["top1"] for item in group).most_common(3)
        per_domain[code] = {
            "count": len(group),
            "top1": rate(sum(item["top1_hit"] for item in group), len(group)),
            "top2": rate(sum(item["top2_hit"] for item in group), len(group)),
            "common_predictions": predicted,
        }

    return {
        "total": len(results),
        "classified": len(classified),
        "top1": rate(sum(item["top1_hit"] for item in classified), len(classified)),
        "top2": rate(sum(item["top2_hit"] for item in classified), len(classified)),
        "confident_share": rate(len(confident), len(classified)),
        "confident_top1": rate(sum(item["top1_hit"] for item in confident), len(confident)),
        "per_domain": per_domain,
    }


# ---- Báo cáo ----


def percent(value: float | None) -> str:
    return "—" if value is None else f"{value * 100:.1f}%"


def build_meta(path: Path, per_domain: int | None) -> dict[str, object]:
    classifier = industry_classifier.load_classifier()

    return {
        "evaluated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "model": classifier.name if classifier else None,
        "source_file": path.name,
        "per_domain": per_domain,
        "seed": RANDOM_SEED,
        "min_confidence": config.INDUSTRY_FILTER_MIN_CONFIDENCE,
    }


def build_report(meta: dict, stats: dict, summary: dict) -> str:
    lines = [
        "# Kết quả phân loại nhóm ngành trên tin tuyển dụng",
        "",
        "File này do script `backend/ml/evaluate_job_classification.py` tự tạo. "
        "Không sửa tay; chạy lại script để cập nhật.",
        "",
        "## Cấu hình",
        "",
        "| Mục | Giá trị |",
        "| --- | --- |",
        f"| Thời điểm chạy | {meta['evaluated_at']} |",
        f"| Mô hình | `{meta['model']}` |",
        "| Dữ liệu | VietJobs (tin tuyển dụng tiếng Việt từ TopCV) |",
        f"| Tổng số tin trong file | {stats['total_rows']} |",
        f"| Lấy mẫu | tối đa {meta['per_domain'] or 'toàn bộ'} tin mỗi nhóm, hạt giống {meta['seed']} |",
        f"| Số tin được đánh giá | {summary['total']} |",
        f"| Số tin phân loại được (đủ 20 từ) | {summary['classified']} |",
        "",
        "## Kết quả tổng hợp",
        "",
        "| Chỉ số | Giá trị |",
        "| --- | ---: |",
        f"| Top-1 đúng | {percent(summary['top1'])} |",
        f"| Top-2 đúng | {percent(summary['top2'])} |",
        f"| Tỉ lệ tin có độ tin cậy từ {meta['min_confidence']} | {percent(summary['confident_share'])} |",
        f"| Top-1 đúng trong nhóm tin đó | {percent(summary['confident_top1'])} |",
        "",
        "Một dự đoán được tính là đúng nếu ngành dự đoán nằm trong tập ngành chấp "
        "nhận của nhóm nghề (bảng cuối). Top-2 đúng là chỉ số sát với cách bộ lọc "
        "so hai ngành cao nhất của tin với hai ngành cao nhất của CV.",
        "",
        "## Kết quả từng nhóm nghề",
        "",
        "| Nhóm nghề VietJobs | Số tin | Top-1 đúng | Top-2 đúng | Mô hình hay đoán |",
        "| --- | ---: | ---: | ---: | --- |",
    ]

    for code, item in summary["per_domain"].items():
        common = ", ".join(
            f"{label_display_name(label)} ({count})"
            for label, count in item["common_predictions"]
        )
        lines.append(
            f"| {DOMAIN_NAMES[code]} | {item['count']} | {percent(item['top1'])} | "
            f"{percent(item['top2'])} | {common} |"
        )

    lines += [
        "",
        "## Ánh xạ nhóm nghề sang ngành của mô hình",
        "",
        "| Nhóm nghề VietJobs | Số tin trong file | Ngành chấp nhận |",
        "| --- | ---: | --- |",
    ]

    for code, name, _keys, labels in VIETJOBS_DOMAINS:
        accepted = ", ".join(label_display_name(label) for label in labels) or "không đánh giá"
        lines.append(f"| {name} | {stats['by_domain'].get(code, 0)} | {accepted} |")

    if stats["unknown_categories"]:
        lines += [
            "",
            "Giá trị `category` không nhận ra, đã bỏ qua: "
            + ", ".join(f"`{name}` ({count})" for name, count in stats["unknown_categories"].items()),
        ]

    lines += [
        "",
        "## Giới hạn",
        "",
        "- Nhóm nghề của VietJobs rộng hơn ngành của mô hình, nên tập ngành chấp nhận "
        "là ánh xạ do người làm đề án chọn; ánh xạ khác sẽ cho con số khác.",
        "- Mỗi tin trong VietJobs chỉ có một nhóm nghề, trong khi nhiều tin thực tế "
        "thuộc hai nhóm (ví dụ kinh doanh phần mềm).",
        "- Mô hình học từ CV tiếng Anh; tin tuyển dụng tiếng Việt khác cả về ngôn ngữ "
        "lẫn văn phong.",
        "",
    ]

    return "\n".join(lines)


def save_results(meta: dict, stats: dict, summary: dict, results: list[dict]) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_PATH.write_text(
        json.dumps(
            {"meta": meta, "stats": stats, "summary": summary, "results": results},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )


def write_report(text: str, path: Path | None = None) -> None:
    target = path or REPORT_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Đánh giá phân loại ngành trên tin tuyển dụng VietJobs.")
    parser.add_argument("--file", type=Path, default=None, help="Đường dẫn file CSV của VietJobs.")
    parser.add_argument(
        "--per-domain",
        type=int,
        default=DEFAULT_PER_DOMAIN,
        help="Số tin tối đa lấy ngẫu nhiên mỗi nhóm nghề, 0 là lấy toàn bộ.",
    )

    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    path = find_vietjobs_file(args.file or VIETJOBS_DIR)

    if path is None:
        print(f"Chưa có file CSV của VietJobs trong {VIETJOBS_DIR}. Xem backend/data/README.md.")
        return 1

    if not industry_classifier.is_available():
        print(
            "Mô hình phân loại ngành chưa dùng được. Kiểm tra file "
            f"{config.INDUSTRY_MODEL_PATH} và mô hình Sentence Transformers."
        )
        return 1

    try:
        rows = read_vietjobs(path)
    except ValueError as error:
        print(error)
        return 1

    evaluated, stats = prepare_rows(rows)

    for name, count in stats["unknown_categories"].items():
        print(f"Cảnh báo: không nhận ra nhóm nghề '{name}' ({count} tin), đã bỏ qua")

    per_domain = args.per_domain or None
    sample = sample_rows(evaluated, per_domain)

    if not sample:
        print("Không có tin nào để đánh giá.")
        return 1

    print(f"Đánh giá {len(sample)} tin từ {path.name}...")
    results = evaluate(sample)
    summary = summarize(results)
    meta = build_meta(path, per_domain)
    save_results(meta, stats, summary, results)
    write_report(build_report(meta, stats, summary))

    print()
    print(f"Top-1 đúng: {percent(summary['top1'])}")
    print(f"Top-2 đúng: {percent(summary['top2'])}")
    print(f"Báo cáo: {REPORT_PATH}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
