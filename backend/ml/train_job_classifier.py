"""Huấn luyện mô hình đoán nhóm nghề cho tin tuyển dụng trên bộ VietJobs.

Mô hình ngành của CV (ml/train.py) học từ CV tiếng Anh và đoán sai nhiều khi
dùng cho tin tuyển dụng tiếng Việt (docs/job-classification-results.md). Script
này huấn luyện một mô hình riêng cho tin tuyển dụng, học thẳng từ 16 nhóm nghề
của VietJobs, rồi so bộ lọc cũ và bộ lọc mới trên cùng một tập tin kiểm thử.

Các bước:

  1. Đọc VietJobs, gán nhóm nghề (app/job_domains.py), ghép văn bản tin bằng
     đúng hàm build_job_text của hệ thống, làm sạch, bỏ tin quá ngắn và tin
     trùng nội dung.
  2. Lấy tối đa --per-domain tin mỗi nhóm, chia 80/20 theo tỉ lệ từng nhóm.
  3. So bốn cấu hình như mô hình CV (TF-IDF hoặc embedding, Logistic
     Regression hoặc SVM), chọn C bằng kiểm định chéo 5 phần theo macro F1.
     Chỉ cấu hình embedding được đưa vào hệ thống, vì tin tuyển dụng có thể
     viết bằng tiếng Anh.
  4. Đo bộ lọc trên tập kiểm thử:
       cũ   hai ngành cao nhất do mô hình CV đoán cho tin
       mới  các ngành CV thuộc hai nhóm nghề cao nhất do mô hình mới đoán;
            nếu một trong hai nhóm không có ngành CV tương ứng thì luôn giữ
     Giữ đúng: tỉ lệ tin được giữ lại cho CV cùng lĩnh vực.
     Loại đúng: tỉ lệ tin bị loại với CV thuộc lĩnh vực không liên quan.

Chạy tại thư mục backend (cần VietJobs, xem backend/data/README.md):

  .venv\\Scripts\\python.exe -m ml.train_job_classifier

Lần chạy đầu phải sinh vector cho vài chục nghìn tin nên mất khá lâu; vector
được lưu trong data/job_eval/ để các lần sau dùng lại.
"""

import argparse
import json
import platform
import random
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import sklearn

from app import config, industry_classifier, industry_features
from app.industry_labels import label_display_name
from app.industry_text import clean_classifier_text, count_words
from app.job_domains import DOMAIN_LABELS, DOMAIN_NAMES, VIETJOBS_DOMAINS, is_evaluated, map_category
from app.job_skills import build_job_text
from ml import dataset, training
from ml.evaluate_job_classification import VIETJOBS_DIR, find_vietjobs_file, read_vietjobs
from ml.train import load_or_embed


MODELS_DIR = config.BACKEND_DIR / "models"
MODEL_FILE = MODELS_DIR / "job_classifier.joblib"
MODEL_INFO_FILE = MODELS_DIR / "job_classifier.json"
REPORT_FILE = config.BACKEND_DIR.parent / "docs" / "job-classifier-results.md"

CACHE_DIR = config.BACKEND_DIR / "data" / "job_eval"
TRAIN_CACHE = CACHE_DIR / "embeddings-train.npz"
TEST_CACHE = CACHE_DIR / "embeddings-test.npz"

DEFAULT_PER_DOMAIN = 1500
RANDOM_SEED = 42

# Tin ngắn hơn mức này không được phân loại, giống quy tắc khi dự đoán.
MIN_WORDS = industry_classifier.MIN_WORDS

# Tăng khi đổi cấu trúc file mô hình.
MODEL_FORMAT_VERSION = 1

DOMAIN_CODES = [code for code, _name, _keys, _labels in VIETJOBS_DOMAINS]


# ---- Dữ liệu ----


# Biến các dòng VietJobs thành bản ghi id, label (mã nhóm nghề), text.
def build_records(rows: list[dict[str, str]]) -> tuple[list[dict[str, str]], dict]:
    stats = Counter(total=len(rows), unknown_category=0, too_short=0, duplicate=0)
    records: list[dict[str, str]] = []
    seen: set[str] = set()

    for index, row in enumerate(rows, start=1):
        domain = map_category(row.get("category"))

        if domain is None:
            stats["unknown_category"] += 1
            continue

        text = clean_classifier_text(
            build_job_text(row.get("job_title"), row.get("description"), row.get("requirements_text"))
        )

        if count_words(text) < MIN_WORDS:
            stats["too_short"] += 1
            continue

        key = text.lower()

        if key in seen:
            stats["duplicate"] += 1
            continue

        seen.add(key)
        records.append({"id": f"job-{index}", "label": domain, "text": text})

    stats["kept"] = len(records)

    return records, dict(stats)


# Lấy ngẫu nhiên tối đa per_domain bản ghi mỗi nhóm, hạt giống cố định.
def cap_per_domain(
    records: list[dict[str, str]],
    per_domain: int | None,
    seed: int = RANDOM_SEED,
) -> list[dict[str, str]]:
    groups: dict[str, list[dict[str, str]]] = defaultdict(list)

    for record in records:
        groups[record["label"]].append(record)

    generator = random.Random(seed)
    result: list[dict[str, str]] = []

    for label in sorted(groups):
        items = groups[label]

        if per_domain and len(items) > per_domain:
            items = generator.sample(items, per_domain)

        result.extend(items)

    return result


# ---- So bộ lọc cũ và mới ----


# Hai nhãn có xác suất cao nhất của từng dòng.
def top_two(probabilities, classes: list[str]) -> list[list[str]]:
    order = np.argsort(-np.asarray(probabilities), axis=1)[:, :2]

    return [[str(classes[index]) for index in row] for row in order]


# Tập ngành CV mà một tin sẽ khớp theo cách lọc mới. None nghĩa là luôn giữ,
# vì một trong các nhóm nghề của tin không có ngành CV tương ứng.
def label_set_from_domains(domains: list[str]) -> set[str] | None:
    labels: set[str] = set()

    for domain in domains:
        accepted = DOMAIN_LABELS.get(domain, set())

        if not accepted:
            return None

        labels |= accepted

    return labels


# Bộ lọc giữ tin nếu tập ngành của tin giao với ngành của CV.
def keeps(job_labels: set[str] | None, cv_labels: set[str]) -> bool:
    return job_labels is None or bool(job_labels & cv_labels)


# Giữ đúng và loại đúng của một cách lọc trên tập tin kiểm thử.
# CV cùng lĩnh vực với tin được coi là CV có ngành thuộc tập ngành chấp nhận
# của nhóm nghề đó; lĩnh vực không liên quan là nhóm có tập ngành rời nhau.
def filter_metrics(
    true_domains: list[str],
    job_label_sets: list[set[str] | None],
) -> dict[str, object]:
    kept: list[bool] = []
    excluded: list[bool] = []
    always: list[bool] = []
    kept_by_domain: dict[str, list[bool]] = defaultdict(list)
    evaluated_domains = [code for code in DOMAIN_CODES if is_evaluated(code)]

    for domain, job_labels in zip(true_domains, job_label_sets):
        if not is_evaluated(domain):
            continue

        own = DOMAIN_LABELS[domain]
        always.append(job_labels is None)
        hit = keeps(job_labels, own)
        kept.append(hit)
        kept_by_domain[domain].append(hit)

        for other in evaluated_domains:
            if other != domain and DOMAIN_LABELS[other].isdisjoint(own):
                excluded.append(not keeps(job_labels, DOMAIN_LABELS[other]))

    return {
        "jobs": len(kept),
        "kept_same_field": statistics.fmean(kept) if kept else None,
        "excluded_other_field": statistics.fmean(excluded) if excluded else None,
        "always_kept": statistics.fmean(always) if always else None,
        "kept_by_domain": {
            domain: statistics.fmean(values) for domain, values in kept_by_domain.items()
        },
    }


# Cách lọc cũ: hai ngành CV cao nhất do mô hình ngành của CV đoán cho tin.
def old_label_sets(pipeline, vectors) -> list[set[str]]:
    classes = [str(label) for label in pipeline.classes_]

    return [set(pair) for pair in top_two(pipeline.predict_proba(vectors), classes)]


# Cách lọc mới: các ngành CV thuộc hai nhóm nghề cao nhất.
def new_label_sets(pipeline, features) -> list[set[str] | None]:
    classes = [str(label) for label in pipeline.classes_]

    return [
        label_set_from_domains(pair)
        for pair in top_two(pipeline.predict_proba(features), classes)
    ]


# ---- Báo cáo ----


def percent(value: float | None) -> str:
    return "—" if value is None else f"{value * 100:.1f}%"


def score(value: float) -> str:
    return f"{value:.3f}"


def build_report(
    meta: dict,
    stats: dict,
    counts: dict[str, dict[str, int]],
    models: list[training.TrainedModel],
    results: dict[str, training.Evaluation],
    deployed: training.TrainedModel | None,
    comparison: dict[str, dict] | None,
) -> str:
    lines = [
        "# Kết quả mô hình nhóm nghề cho tin tuyển dụng",
        "",
        "File này do script `backend/ml/train_job_classifier.py` tự tạo. Không sửa tay; "
        "chạy lại script để cập nhật.",
        "",
        f"- Ngày chạy: {meta['trained_at']}",
        f"- Mô hình embedding: `{meta['embedding_model'] or 'không dùng được'}`",
        f"- Python {meta['python']}, scikit-learn {meta['sklearn']}",
        f"- Lấy tối đa {meta['per_domain'] or 'toàn bộ'} tin mỗi nhóm nghề, hạt giống "
        f"{RANDOM_SEED}. Hệ số C chọn trong {{0.1, 1, 10, 100}} bằng kiểm định chéo "
        "5 phần trên tập huấn luyện, theo macro F1.",
        "",
        "## 1. Dữ liệu",
        "",
        "| Mục | Số lượng |",
        "|---|---:|",
        f"| Tổng số tin trong VietJobs | {stats['total']} |",
        f"| Loại vì không nhận ra nhóm nghề | {stats['unknown_category']} |",
        f"| Loại vì quá ngắn (dưới {MIN_WORDS} từ) | {stats['too_short']} |",
        f"| Loại vì trùng nội dung | {stats['duplicate']} |",
        f"| Còn lại | {stats['kept']} |",
        f"| Tập huấn luyện | {sum(counts['train'].values())} |",
        f"| Tập kiểm thử | {sum(counts['test'].values())} |",
        "",
        "| Nhóm nghề | Huấn luyện | Kiểm thử |",
        "|---|---:|---:|",
    ]

    for code in DOMAIN_CODES:
        lines.append(
            f"| {DOMAIN_NAMES[code]} | {counts['train'].get(code, 0)} | {counts['test'].get(code, 0)} |"
        )

    lines += [
        "",
        "## 2. So sánh các cấu hình",
        "",
        "| Cấu hình | C | Macro F1 (CV 5 phần) | Accuracy | Macro F1 | Top-2 | Thời gian huấn luyện |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]

    for model in models:
        result = results[model.config.name]
        mark = " (chọn)" if deployed and model.config.name == deployed.config.name else ""
        lines.append(
            f"| {model.config.description}{mark} | {model.best_c:g} | {score(model.cv_macro_f1)} "
            f"| {percent(result.accuracy)} | {score(result.macro_f1)} "
            f"| {percent(result.top2_accuracy)} | {model.fit_seconds:.0f} giây |"
        )

    lines += [
        "",
        "Chỉ cấu hình embedding được đưa vào hệ thống vì mô hình đa ngôn ngữ đọc được "
        "cả tin tiếng Anh; hai cấu hình TF-IDF chỉ làm mốc so sánh. Trong hai cấu hình "
        "embedding, chọn cấu hình có macro F1 kiểm định chéo cao hơn.",
    ]

    if deployed:
        evaluation = results[deployed.config.name]
        lines += [
            "",
            "## 3. Chỉ số từng nhóm nghề (mô hình được chọn, tập kiểm thử)",
            "",
            "| Nhóm nghề | Precision | Recall | F1 | Số tin |",
            "|---|---:|---:|---:|---:|",
        ]

        for code in evaluation.labels:
            values = evaluation.per_label[code]
            lines.append(
                f"| {DOMAIN_NAMES[code]} | {score(values['precision'])} | {score(values['recall'])} "
                f"| {score(values['f1'])} | {values['support']} |"
            )

        lines += [
            "",
            "Các cặp nhầm lẫn nhiều nhất:",
            "",
            "| Nhóm thật | Mô hình đoán | Số tin |",
            "|---|---|---:|",
        ]

        for truth, guess, count in evaluation.mistakes[:10]:
            lines.append(f"| {DOMAIN_NAMES[truth]} | {DOMAIN_NAMES[guess]} | {count} |")

        if not evaluation.mistakes:
            lines.append("| Không có tin nào bị đoán sai | | 0 |")

    lines += ["", "## 4. So sánh bộ lọc cũ và mới trên tập kiểm thử", ""]

    if not comparison:
        lines.append("Chưa so sánh được: cần cả mô hình ngành của CV và mô hình mới dùng được.")
    else:
        old, new = comparison["old"], comparison["new"]
        lines += [
            "| Chỉ số | Bộ lọc cũ (mô hình CV đoán tin) | Bộ lọc mới (mô hình nhóm nghề) |",
            "|---|---:|---:|",
            f"| Số tin được đo | {old['jobs']} | {new['jobs']} |",
            f"| Giữ đúng: tin còn lại cho CV cùng lĩnh vực | {percent(old['kept_same_field'])} "
            f"| {percent(new['kept_same_field'])} |",
            f"| Loại đúng: tin bị loại với CV lĩnh vực không liên quan | "
            f"{percent(old['excluded_other_field'])} | {percent(new['excluded_other_field'])} |",
            f"| Tin luôn được giữ vì một nhóm nghề đoán ra không có ngành CV tương ứng | "
            f"{percent(old['always_kept'])} | {percent(new['always_kept'])} |",
            "",
            "Giữ đúng càng cao thì bộ lọc càng ít loại oan tin phù hợp. Loại đúng càng "
            "cao thì bộ lọc càng bớt được tin khác ngành. Bộ lọc tốt cần cả hai.",
            "",
            "| Nhóm nghề | Giữ đúng (cũ) | Giữ đúng (mới) |",
            "|---|---:|---:|",
        ]

        for code in DOMAIN_CODES:
            if code in new["kept_by_domain"]:
                lines.append(
                    f"| {DOMAIN_NAMES[code]} | {percent(old['kept_by_domain'].get(code))} "
                    f"| {percent(new['kept_by_domain'][code])} |"
                )

    lines += [
        "",
        "## 5. Ánh xạ nhóm nghề sang ngành của CV",
        "",
        "| Nhóm nghề | Ngành CV tương ứng |",
        "|---|---|",
    ]

    for code, name, _keys, labels in VIETJOBS_DOMAINS:
        accepted = ", ".join(label_display_name(label) for label in labels) or "không có, tin luôn được giữ"
        lines.append(f"| {name} | {accepted} |")

    lines += [
        "",
        "## Giới hạn",
        "",
        "- Nhãn nhóm nghề do TopCV và nhóm tác giả VietJobs gán; mỗi tin chỉ có một nhóm.",
        "- Chỉ số giữ đúng và loại đúng giả định CV có ngành nằm trong tập ngành của "
        "nhóm nghề; CV thật chỉ có hai ngành cao nhất nên con số thực tế có thể thấp hơn.",
        "- Ánh xạ nhóm nghề sang ngành CV do người làm đề án chọn.",
        "",
    ]

    return "\n".join(lines)


# ---- Lưu mô hình ----


def save_model(model: training.TrainedModel, evaluation: training.Evaluation, meta: dict) -> None:
    info = {
        "format_version": MODEL_FORMAT_VERSION,
        "config": model.config.name,
        "description": model.config.description,
        "embedding_model": meta["embedding_model"],
        "words_per_chunk": industry_features.WORDS_PER_CHUNK,
        "max_chunks": industry_features.MAX_CHUNKS,
        "labels": [str(label) for label in model.pipeline.classes_],
        "domain_labels": {code: sorted(labels) for code, labels in DOMAIN_LABELS.items()},
        "best_c": model.best_c,
        "cv_macro_f1": round(model.cv_macro_f1, 4),
        "test_accuracy": round(evaluation.accuracy, 4),
        "test_macro_f1": round(evaluation.macro_f1, 4),
        "test_top2_accuracy": round(evaluation.top2_accuracy, 4),
        "trained_at": meta["trained_at"],
        "python": meta["python"],
        "sklearn": meta["sklearn"],
    }

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump({"info": info, "pipeline": model.pipeline}, MODEL_FILE)
    MODEL_INFO_FILE.write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")


# ---- Chạy ----


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Huấn luyện mô hình nhóm nghề cho tin tuyển dụng.")
    parser.add_argument("--file", type=Path, default=None, help="Đường dẫn file CSV của VietJobs.")
    parser.add_argument(
        "--per-domain",
        type=int,
        default=DEFAULT_PER_DOMAIN,
        help="Số tin tối đa mỗi nhóm nghề, 0 là lấy toàn bộ (chạy rất lâu).",
    )

    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    path = find_vietjobs_file(args.file or VIETJOBS_DIR)

    if path is None:
        print(f"Chưa có file CSV của VietJobs trong {VIETJOBS_DIR}. Xem backend/data/README.md.")
        return 1

    try:
        rows = read_vietjobs(path)
    except ValueError as error:
        print(error)
        return 1

    records, stats = build_records(rows)
    per_domain = args.per_domain or None
    records = cap_per_domain(records, per_domain)

    try:
        train, test = dataset.split_records(records)
    except ValueError as error:
        print(error)
        return 1

    counts = {"train": dataset.count_by_label(train), "test": dataset.count_by_label(test)}
    train_labels = [record["label"] for record in train]
    test_labels = [record["label"] for record in test]
    labels = [code for code in DOMAIN_CODES if code in set(train_labels) | set(test_labels)]

    print(f"Tập huấn luyện {len(train)} tin, kiểm thử {len(test)} tin, {len(labels)} nhóm nghề.")

    features = {
        training.FEATURE_TEXT: {
            "train": [record["text"] for record in train],
            "test": [record["text"] for record in test],
        },
    }

    print("\nĐang nạp mô hình embedding...")
    embedding_model = industry_features.get_embedding_model_name()

    if embedding_model is None:
        print("  Không nạp được Sentence Transformers: chỉ chạy TF-IDF, không lưu mô hình.")
    else:
        train_vectors = load_or_embed(train, TRAIN_CACHE, embedding_model, "Tin huấn luyện")
        test_vectors = load_or_embed(test, TEST_CACHE, embedding_model, "Tin kiểm thử")

        if train_vectors is None or test_vectors is None:
            print("  Sinh vector thất bại, bỏ qua các cấu hình embedding.")
            embedding_model = None
        else:
            features[training.FEATURE_EMBEDDING] = {"train": train_vectors, "test": test_vectors}

    models: list[training.TrainedModel] = []
    results: dict[str, training.Evaluation] = {}

    for model_config in training.CONFIGS:
        if model_config.feature not in features:
            continue

        print(f"\nHuấn luyện {model_config.description}...")
        model = training.train_config(model_config, features[model_config.feature]["train"], train_labels)
        models.append(model)
        results[model_config.name] = training.evaluate(
            model, features[model_config.feature]["test"], test_labels, labels
        )
        print(
            f"  C={model.best_c:g}, macro F1 kiểm định chéo {model.cv_macro_f1:.3f}, "
            f"accuracy kiểm thử {results[model_config.name].accuracy:.3f}"
        )

    deployed = training.select_deployed(models)
    comparison = None

    if deployed is not None:
        test_features = features[deployed.config.feature]["test"]
        new_sets = new_label_sets(deployed.pipeline, test_features)
        old_classifier = industry_classifier.load_classifier()

        if old_classifier is not None:
            comparison = {
                "old": filter_metrics(test_labels, old_label_sets(old_classifier.pipeline, test_vectors)),
                "new": filter_metrics(test_labels, new_sets),
            }
        else:
            print("\nMô hình ngành của CV chưa dùng được, bỏ qua phần so sánh bộ lọc.")

    meta = {
        "trained_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "embedding_model": embedding_model,
        "per_domain": per_domain,
        "python": platform.python_version(),
        "sklearn": sklearn.__version__,
    }

    if deployed is not None:
        save_model(deployed, results[deployed.config.name], meta)
        print(f"\nĐã lưu mô hình: {MODEL_FILE}")

    REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)
    REPORT_FILE.write_text(
        build_report(meta, stats, counts, models, results, deployed, comparison),
        encoding="utf-8",
    )
    print(f"Báo cáo: {REPORT_FILE}")

    if comparison:
        print(
            f"\nGiữ đúng: cũ {percent(comparison['old']['kept_same_field'])}, "
            f"mới {percent(comparison['new']['kept_same_field'])}"
        )
        print(
            f"Loại đúng: cũ {percent(comparison['old']['excluded_other_field'])}, "
            f"mới {percent(comparison['new']['excluded_other_field'])}"
        )

    return 0


if __name__ == "__main__":
    sys.exit(main())
