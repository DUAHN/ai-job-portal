"""So sánh điểm ngữ nghĩa giữa cách tính cũ và cách tính mới.

  Cách cũ   đưa nguyên văn bản vào mô hình. Mô hình chỉ đọc khoảng 128 token
            đầu, nên phần lớn CV và tin bị bỏ qua.
  Cách mới  chia văn bản thành đoạn 80 từ (tối đa 8 đoạn), lấy trung bình
            vector các đoạn (app/job_embeddings.py, app/industry_features.py).

Điểm cao hơn chưa chắc là tốt hơn: lấy trung bình vector làm mọi văn bản giống
nhau hơn, nên điểm của cả tin hợp lẫn tin không hợp đều có thể tăng. Vì vậy
script đo xem mỗi cách **phân biệt** tin cùng ngành với tin khác ngành tốt đến
đâu, không chỉ đo điểm trung bình.

Dữ liệu (tải theo backend/data/README.md):

  CV   tập kiểm thử Kaggle (data/processed/test.csv, tiếng Anh), và CV tiếng
       Việt tự thu (data/private/vi_test.csv) nếu có
  Tin  phần kiểm thử của bộ VietJobs (cùng cách chia với mô hình nhóm nghề),
       bỏ ba nhóm không có ngành CV tương ứng

Một tin được coi là "cùng ngành" với CV nếu ngành của CV nằm trong tập ngành
của nhóm nghề của tin (VIETJOBS_DOMAINS trong app/job_domains.py).

Chỉ số, tính cho từng CV rồi lấy trung bình:

  Điểm TB cùng ngành / khác ngành   điểm ngữ nghĩa trung bình, thang 0 đến 100
  Khoảng cách                       hiệu của hai số trên
  AUC                               xác suất một tin cùng ngành được điểm cao
                                    hơn một tin khác ngành (0,5 là đoán mò)
  P@10                              tỉ lệ tin cùng ngành trong 10 tin điểm cao nhất
  MRR                               1 / vị trí của tin cùng ngành đầu tiên

Cách chạy, tại thư mục backend (cần mô hình embedding thật):

    .venv\\Scripts\\python.exe -m ml.compare_semantic_scoring
    .venv\\Scripts\\python.exe -m ml.compare_semantic_scoring --cvs-per-label 10 --jobs-per-domain 40

Kết quả ghi ra docs/semantic-scoring-comparison.md (chỉ có số liệu, không có
nội dung CV) và backend/data/semantic_eval/results.json (không commit).
"""

import argparse
import json
import random
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from app import config, embedding, industry_features
from app.industry_labels import label_display_name
from app.job_domains import DOMAIN_LABELS, DOMAIN_NAMES
from ml import dataset
from ml.evaluate_job_classification import VIETJOBS_DIR, find_vietjobs_file, read_vietjobs
from ml.train_job_classifier import DEFAULT_PER_DOMAIN, build_records, cap_per_domain


OUTPUT_DIR = config.BACKEND_DIR / "data" / "semantic_eval"
RESULTS_PATH = OUTPUT_DIR / "results.json"
REPORT_PATH = config.BACKEND_DIR.parent / "docs" / "semantic-scoring-comparison.md"

DEFAULT_CVS_PER_LABEL = 5
DEFAULT_JOBS_PER_DOMAIN = 20
RANDOM_SEED = 42
TOP_N = 10
BATCH_SIZE = 64

METHOD_OLD = "old"
METHOD_NEW = "new"
METHOD_NAMES = {
    METHOD_OLD: "Cũ: nguyên văn bản",
    METHOD_NEW: "Mới: chia đoạn 80 từ",
}

GROUP_EN = "en"
GROUP_VI = "vi"
GROUP_NAMES = {
    GROUP_EN: "CV tiếng Anh từ Kaggle",
    GROUP_VI: "CV tiếng Việt tự thu",
}

# Các mức hiển thị trên giao diện (frontend/src/lib/matchScore.ts).
BANDS = ((75, "Từ 75"), (50, "50 đến dưới 75"), (30, "30 đến dưới 50"), (0, "Dưới 30"))


# ---- Dữ liệu ----


# Lấy ngẫu nhiên tối đa per_label CV mỗi ngành, hạt giống cố định.
def sample_per_label(
    records: list[dict[str, str]],
    per_label: int | None,
    seed: int = RANDOM_SEED,
) -> list[dict[str, str]]:
    groups: dict[str, list[dict[str, str]]] = defaultdict(list)

    for record in records:
        groups[record["label"]].append(record)

    generator = random.Random(seed)
    result: list[dict[str, str]] = []

    for label in sorted(groups):
        items = sorted(groups[label], key=lambda item: item["id"])

        if per_label and len(items) > per_label:
            items = generator.sample(items, per_label)

        result.extend(items)

    return result


# CV dùng để so: tập kiểm thử Kaggle và CV tiếng Việt (nếu có).
def load_cvs(
    en_path: Path,
    vi_path: Path | None,
    per_label: int | None,
) -> list[dict[str, str]]:
    cvs = [
        {**record, "group": GROUP_EN}
        for record in sample_per_label(dataset.read_records(en_path), per_label)
    ]

    if vi_path is not None and vi_path.is_file():
        cvs += [{**record, "group": GROUP_VI} for record in dataset.read_records(vi_path)]

    return cvs


# Tin dùng để so: phần kiểm thử của mô hình nhóm nghề, chỉ các nhóm có ngành CV
# tương ứng, tối đa per_domain tin mỗi nhóm.
def load_jobs(rows: list[dict[str, str]], per_domain: int | None) -> list[dict[str, str]]:
    records, _stats = build_records(rows)
    records = cap_per_domain(records, DEFAULT_PER_DOMAIN)
    _train, test = dataset.split_records(records)
    evaluated = [record for record in test if DOMAIN_LABELS.get(record["label"])]

    return sample_per_label(evaluated, per_domain)


def is_relevant(cv_label: str, job_domain: str) -> bool:
    return cv_label in DOMAIN_LABELS.get(job_domain, set())


# ---- Sinh vector ----


def normalize_rows(matrix: np.ndarray) -> np.ndarray:
    lengths = np.linalg.norm(matrix, axis=1, keepdims=True)
    lengths[lengths == 0] = 1.0

    return matrix / lengths


# Cách cũ: nguyên văn bản (đã làm sạch như app/embedding.py) thành một vector.
def embed_old(texts: list[str]) -> np.ndarray | None:
    vectors: list[list[float]] = []

    for start in range(0, len(texts), BATCH_SIZE):
        batch = [embedding.clean_input(text) for text in texts[start:start + BATCH_SIZE]]
        result = embedding.encode_texts(batch)

        if len(result) != len(batch):
            return None

        vectors.extend(result)

    return normalize_rows(np.asarray(vectors, dtype=np.float64))


# Cách mới: chia đoạn, lấy trung bình như app/job_embeddings.py.
def embed_new(texts: list[str]) -> np.ndarray | None:
    vectors: list[list[float]] = []

    for start in range(0, len(texts), BATCH_SIZE):
        result = industry_features.embed_documents(texts[start:start + BATCH_SIZE])

        if result is None:
            return None

        vectors.extend(result)

    return normalize_rows(np.asarray(vectors, dtype=np.float64))


# Điểm ngữ nghĩa của mọi cặp CV và tin, thang 0 đến 100 như job_matches.
def score_matrix(cv_vectors: np.ndarray, job_vectors: np.ndarray) -> np.ndarray:
    return np.clip(cv_vectors @ job_vectors.T, 0.0, 1.0) * 100


# ---- Chỉ số ----


# AUC của một CV: tỉ lệ cặp (tin cùng ngành, tin khác ngành) mà tin cùng ngành
# được điểm cao hơn, bằng điểm tính một nửa.
def auc(relevant: np.ndarray, irrelevant: np.ndarray) -> float:
    higher = (relevant[:, None] > irrelevant[None, :]).mean()
    equal = (relevant[:, None] == irrelevant[None, :]).mean()

    return float(higher + 0.5 * equal)


# Chỉ số xếp hạng của một CV. Tin bằng điểm giữ thứ tự ban đầu.
def ranking_metrics(scores: np.ndarray, relevant_mask: np.ndarray, top_n: int = TOP_N) -> dict[str, float]:
    order = np.argsort(-scores, kind="stable")
    ranked = relevant_mask[order]
    first = int(np.argmax(ranked)) + 1

    return {
        "precision_at_n": float(ranked[:top_n].mean()),
        "reciprocal_rank": 1.0 / first,
    }


def band_shares(scores: np.ndarray) -> dict[str, float]:
    shares: dict[str, float] = {}
    remaining = np.ones(len(scores), dtype=bool)

    for low, name in BANDS:
        inside = remaining & (scores >= low)
        shares[name] = float(inside.mean()) if len(scores) else 0.0
        remaining &= ~inside

    return shares


# Tổng hợp chỉ số của một cách tính trên một nhóm CV.
def summarize(
    matrix: np.ndarray,
    cvs: list[dict[str, str]],
    jobs: list[dict[str, str]],
    indexes: list[int],
) -> dict[str, object] | None:
    per_cv: dict[str, list[float]] = defaultdict(list)
    relevant_scores: list[np.ndarray] = []
    irrelevant_scores: list[np.ndarray] = []

    for index in indexes:
        mask = np.array([is_relevant(cvs[index]["label"], job["label"]) for job in jobs])

        # CV không có tin cùng ngành (hoặc toàn tin cùng ngành) thì không đo được.
        if not mask.any() or mask.all():
            continue

        scores = matrix[index]
        relevant, irrelevant = scores[mask], scores[~mask]
        relevant_scores.append(relevant)
        irrelevant_scores.append(irrelevant)

        per_cv["relevant_mean"].append(float(relevant.mean()))
        per_cv["irrelevant_mean"].append(float(irrelevant.mean()))
        per_cv["auc"].append(auc(relevant, irrelevant))

        for name, value in ranking_metrics(scores, mask).items():
            per_cv[name].append(value)

    if not per_cv:
        return None

    summary: dict[str, object] = {
        name: float(np.mean(values)) for name, values in per_cv.items()
    }
    summary["gap"] = summary["relevant_mean"] - summary["irrelevant_mean"]
    summary["cv_count"] = len(per_cv["auc"])
    summary["bands_relevant"] = band_shares(np.concatenate(relevant_scores))
    summary["bands_irrelevant"] = band_shares(np.concatenate(irrelevant_scores))

    return summary


# Chỉ số theo từng ngành của CV, dùng cho bảng chi tiết.
def summarize_by_label(
    matrices: dict[str, np.ndarray],
    cvs: list[dict[str, str]],
    jobs: list[dict[str, str]],
    indexes: list[int],
) -> dict[str, dict[str, dict[str, object]]]:
    by_label: dict[str, list[int]] = defaultdict(list)

    for index in indexes:
        by_label[cvs[index]["label"]].append(index)

    result: dict[str, dict[str, dict[str, object]]] = {}

    for label in sorted(by_label):
        methods = {
            method: summarize(matrix, cvs, jobs, by_label[label])
            for method, matrix in matrices.items()
        }

        if all(methods.values()):
            result[label] = methods

    return result


def compare(
    cvs: list[dict[str, str]],
    jobs: list[dict[str, str]],
    matrices: dict[str, np.ndarray],
) -> dict[str, object]:
    groups: dict[str, dict[str, object]] = {}

    for group in (GROUP_EN, GROUP_VI):
        indexes = [index for index, cv in enumerate(cvs) if cv["group"] == group]

        if not indexes:
            continue

        methods = {
            method: summarize(matrix, cvs, jobs, indexes)
            for method, matrix in matrices.items()
        }

        if not all(methods.values()):
            continue

        groups[group] = {
            "methods": methods,
            "by_label": summarize_by_label(matrices, cvs, jobs, indexes),
        }

    return groups


# ---- Báo cáo ----


def percent(value: float) -> str:
    return f"{value * 100:.1f}%"


def number(value: float) -> str:
    return f"{value:.1f}"


def signed(value: float, digits: int = 1) -> str:
    return f"{value:+.{digits}f}"


# Nhận xét tự động dựa trên khoảng cách và AUC.
def verdict(old: dict[str, object], new: dict[str, object]) -> str:
    gap_change = new["gap"] - old["gap"]
    auc_change = new["auc"] - old["auc"]
    mean_change = (new["relevant_mean"] + new["irrelevant_mean"] - old["relevant_mean"] - old["irrelevant_mean"]) / 2

    lines = [
        f"- Điểm trung bình thay đổi {signed(mean_change)} điểm.",
        f"- Khoảng cách giữa tin cùng ngành và khác ngành thay đổi {signed(gap_change)} điểm.",
        f"- AUC thay đổi {signed(auc_change, 3)}.",
    ]

    if auc_change >= 0.01:
        lines.append(
            "- Cách mới phân biệt tin cùng ngành và khác ngành **tốt hơn**, "
            "phần tăng điểm không chỉ là do điểm bị nâng đều."
        )
    elif auc_change <= -0.01:
        lines.append(
            "- Cách mới phân biệt **kém hơn** cách cũ, cần xem lại trước khi dùng."
        )
    elif mean_change >= 1:
        lines.append(
            "- Khả năng phân biệt gần như không đổi; phần điểm tăng chủ yếu là "
            "điểm bị nâng đều, nên cân nhắc nâng ngưỡng hiển thị."
        )
    else:
        lines.append("- Hai cách cho kết quả gần như nhau.")

    return "\n".join(lines)


def method_table(methods: dict[str, dict[str, object]]) -> list[str]:
    old, new = methods[METHOD_OLD], methods[METHOD_NEW]
    def ratio(value: float) -> str:
        return f"{value:.3f}"

    # (tên, khóa, cách hiển thị giá trị, cách hiển thị chênh lệch)
    rows = [
        ("Điểm TB tin cùng ngành", "relevant_mean", number, signed),
        ("Điểm TB tin khác ngành", "irrelevant_mean", number, signed),
        ("Khoảng cách", "gap", number, signed),
        ("AUC", "auc", ratio, lambda value: signed(value, 3)),
        (f"P@{TOP_N}", "precision_at_n", percent, lambda value: signed(value * 100) + " điểm %"),
        ("MRR", "reciprocal_rank", ratio, lambda value: signed(value, 3)),
    ]
    lines = [
        f"| Chỉ số | {METHOD_NAMES[METHOD_OLD]} | {METHOD_NAMES[METHOD_NEW]} | Chênh lệch |",
        "|---|---:|---:|---:|",
    ]

    for name, key, fmt, diff in rows:
        lines.append(f"| {name} | {fmt(old[key])} | {fmt(new[key])} | {diff(new[key] - old[key])} |")

    return lines


def band_table(methods: dict[str, dict[str, object]]) -> list[str]:
    lines = [
        "| Mức điểm ngữ nghĩa | Cùng ngành, cũ | Cùng ngành, mới | Khác ngành, cũ | Khác ngành, mới |",
        "|---|---:|---:|---:|---:|",
    ]

    for _low, name in BANDS:
        values = [
            methods[method][key][name]
            for key in ("bands_relevant", "bands_irrelevant")
            for method in (METHOD_OLD, METHOD_NEW)
        ]
        lines.append(f"| {name} | " + " | ".join(percent(value) for value in values) + " |")

    return lines


def label_table(by_label: dict[str, dict[str, dict[str, object]]]) -> list[str]:
    lines = [
        "| Ngành CV | Số CV | AUC cũ | AUC mới | Khoảng cách cũ | Khoảng cách mới |",
        "|---|---:|---:|---:|---:|---:|",
    ]

    for label, methods in by_label.items():
        old, new = methods[METHOD_OLD], methods[METHOD_NEW]
        lines.append(
            f"| {label_display_name(label)} | {old['cv_count']} | {old['auc']:.3f} | {new['auc']:.3f} "
            f"| {number(old['gap'])} | {number(new['gap'])} |"
        )

    return lines


def build_report(meta: dict[str, object], groups: dict[str, object]) -> str:
    lines = [
        "# So sánh điểm ngữ nghĩa: cách cũ và cách chia đoạn",
        "",
        "Tài liệu do `ml/compare_semantic_scoring.py` tạo ra, chỉ gồm số liệu, không có nội dung CV.",
        "",
        f"- Thời điểm chạy: {meta['created_at']}",
        f"- Mô hình embedding: `{meta['embedding_model']}`",
        f"- Số tin: {meta['job_count']} (phần kiểm thử VietJobs, tối đa {meta['jobs_per_domain']} tin mỗi nhóm nghề, "
        f"{meta['domain_count']} nhóm)",
        f"- Số CV tiếng Anh: tối đa {meta['cvs_per_label']} CV mỗi ngành từ tập kiểm thử Kaggle",
        f"- Thời gian sinh vector: cũ {meta['seconds'][METHOD_OLD]:.1f} giây, mới {meta['seconds'][METHOD_NEW]:.1f} giây",
        "",
        "Tin \"cùng ngành\" là tin có nhóm nghề chứa ngành của CV (bảng ánh xạ trong "
        "`app/job_domains.py`). Chỉ so điểm ngữ nghĩa; điểm kỹ năng không đổi giữa hai cách.",
        "",
        "Cách đọc: điểm cao hơn chưa chắc tốt hơn. Cần xem **khoảng cách** và **AUC**: "
        "AUC là xác suất một tin cùng ngành được điểm cao hơn một tin khác ngành "
        "(0,5 là đoán mò, 1 là luôn đúng). P@10 là tỉ lệ tin cùng ngành trong 10 tin "
        "điểm cao nhất, MRR là 1 chia cho vị trí của tin cùng ngành đầu tiên.",
    ]

    for group, data in groups.items():
        methods = data["methods"]
        lines += [
            "",
            f"## {GROUP_NAMES[group]} ({methods[METHOD_OLD]['cv_count']} CV)",
            "",
            *method_table(methods),
            "",
            "### Nhận xét",
            "",
            verdict(methods[METHOD_OLD], methods[METHOD_NEW]),
            "",
            "### Phân bố theo mức hiển thị",
            "",
            "Tỉ lệ cặp CV và tin rơi vào từng mức, tính trên điểm ngữ nghĩa (giao diện "
            "dùng các mức này cho điểm tổng, gồm 60% điểm ngữ nghĩa). Nếu tin khác ngành "
            "cũng dồn lên mức cao thì nên nâng ngưỡng hiển thị.",
            "",
            *band_table(methods),
            "",
            "### Theo ngành của CV",
            "",
            *label_table(data["by_label"]),
        ]

    if GROUP_EN in groups and GROUP_VI not in groups:
        lines += [
            "",
            "## Lưu ý",
            "",
            "CV Kaggle là tiếng Anh còn tin VietJobs là tiếng Việt, nên đây là so khớp "
            "khác ngôn ngữ. Khi có CV tiếng Việt trong `data/private/`, script tự đo "
            "thêm nhóm đó, sát với cách hệ thống được dùng thực tế hơn.",
        ]

    return "\n".join(lines) + "\n"


# ---- Chạy ----


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="So sánh điểm ngữ nghĩa cách cũ và cách chia đoạn.")
    parser.add_argument("--file", type=Path, default=None, help="Đường dẫn file CSV của VietJobs.")
    parser.add_argument("--cvs-per-label", type=int, default=DEFAULT_CVS_PER_LABEL, help="Số CV tiếng Anh mỗi ngành.")
    parser.add_argument("--jobs-per-domain", type=int, default=DEFAULT_JOBS_PER_DOMAIN, help="Số tin mỗi nhóm nghề.")
    parser.add_argument("--no-vi", action="store_true", help="Không dùng CV tiếng Việt tự thu.")

    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    if not dataset.TEST_FILE.is_file():
        print(f"Chưa có {dataset.TEST_FILE}. Chạy trước: .venv\\Scripts\\python.exe -m ml.prepare_data")
        return 1

    path = find_vietjobs_file(args.file or VIETJOBS_DIR)

    if path is None:
        print(f"Chưa có file CSV của VietJobs trong {VIETJOBS_DIR}. Xem backend/data/README.md.")
        return 1

    print("Đang nạp mô hình embedding...")
    model_name = industry_features.get_embedding_model_name()

    if model_name is None:
        print("Không dùng được mô hình embedding, không so sánh được (cả hai cách đều cần mô hình).")
        return 1

    try:
        jobs = load_jobs(read_vietjobs(path), args.jobs_per_domain or None)
    except ValueError as error:
        print(error)
        return 1

    cvs = load_cvs(
        dataset.TEST_FILE,
        None if args.no_vi else dataset.VI_TEST_FILE,
        args.cvs_per_label or None,
    )
    print(f"{len(cvs)} CV, {len(jobs)} tin.")

    matrices: dict[str, np.ndarray] = {}
    seconds: dict[str, float] = {}

    for method, embed in ((METHOD_OLD, embed_old), (METHOD_NEW, embed_new)):
        print(f"Sinh vector: {METHOD_NAMES[method]}...")
        started = time.perf_counter()
        cv_vectors = embed([cv["text"] for cv in cvs])
        job_vectors = embed([job["text"] for job in jobs])
        seconds[method] = time.perf_counter() - started

        if cv_vectors is None or job_vectors is None:
            print("Sinh vector thất bại.")
            return 1

        matrices[method] = score_matrix(cv_vectors, job_vectors)

    groups = compare(cvs, jobs, matrices)

    if not groups:
        print("Không có CV nào đo được (cần CV có cả tin cùng ngành và khác ngành).")
        return 1

    meta = {
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "embedding_model": model_name,
        "job_count": len(jobs),
        "domain_count": len({job["label"] for job in jobs}),
        "jobs_per_domain": args.jobs_per_domain,
        "cvs_per_label": args.cvs_per_label,
        "domains": {code: DOMAIN_NAMES[code] for code in sorted({job["label"] for job in jobs})},
        "seconds": seconds,
    }

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_PATH.write_text(
        json.dumps({"meta": meta, "groups": groups}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    REPORT_PATH.write_text(build_report(meta, groups), encoding="utf-8")

    for group, data in groups.items():
        old, new = data["methods"][METHOD_OLD], data["methods"][METHOD_NEW]
        print(f"\n{GROUP_NAMES[group]}:")
        print(f"  Khoảng cách: cũ {number(old['gap'])}, mới {number(new['gap'])}")
        print(f"  AUC:         cũ {old['auc']:.3f}, mới {new['auc']:.3f}")
        print(f"  P@{TOP_N}:        cũ {percent(old['precision_at_n'])}, mới {percent(new['precision_at_n'])}")

    print(f"\nBáo cáo: {REPORT_PATH}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
