"""Học tỉ lệ giữa điểm ngữ nghĩa và điểm kỹ năng trong điểm tổng.

Trước đây điểm tổng = 0,6 * ngữ nghĩa + 0,4 * kỹ năng, tỉ lệ chọn bằng cảm tính.
Script này chọn tỉ lệ bằng dữ liệu: thử nhiều trọng số ngữ nghĩa (trọng số kỹ
năng = 1 - trọng số ngữ nghĩa), chọn trọng số xếp tin cùng ngành với CV lên
trên tin khác ngành tốt nhất.

Dữ liệu và nhãn "cùng ngành" giống ml/compare_semantic_scoring.py (CV ResumeAtlas,
CV tiếng Việt tự thu, tin VietJobs). Để tránh chọn riêng cho dữ liệu đã dùng:

  - CV được chia đôi theo từng ngành: một nửa để chọn trọng số, một nửa chưa
    từng thấy để kiểm tra lại.
  - Chỉ số chọn là AUC trung bình theo CV (xác suất tin cùng ngành được điểm
    cao hơn tin khác ngành); hòa thì xét MRR, rồi chọn trọng số gần mặc định.
  - Trọng số mỗi thành phần không nhỏ hơn MIN_WEIGHT, vì điểm kỹ năng còn cho
    người dùng biết kỹ năng nào đã khớp, đã thiếu.
  - Trọng số học được chỉ dùng nếu trên nửa kiểm tra nó hơn tỉ lệ mặc định ít
    nhất MIN_GAIN AUC. Không thì giữ tỉ lệ mặc định.

Cách chạy, tại thư mục backend (cần mô hình embedding thật và dữ liệu theo
backend/data/README.md):

    .venv\\Scripts\\python.exe -m ml.learn_score_weights
    .venv\\Scripts\\python.exe -m ml.learn_score_weights --cvs-per-label 10 --jobs-per-domain 40

Kết quả ghi ra backend/models/score_weights.json (app/score_weights.py đọc file
này) và docs/score-weights-results.md (chỉ có số liệu, không có nội dung CV).
Trọng số gắn với mô hình embedding và cách chia đoạn đã dùng; đổi một trong hai
thì phải chạy lại. Điểm tổng đổi nên cần chạy lại cả ml.compare_semantic_scoring
để xem các ngưỡng 80/60/40 còn hợp không.
"""

import argparse
import json
import random
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from app import config, industry_features, score_weights
from ml import dataset
from ml.compare_semantic_scoring import (
    DEFAULT_CVS_PER_LABEL,
    DEFAULT_JOBS_PER_DOMAIN,
    GROUP_NAMES,
    RANDOM_SEED,
    embed_new,
    load_cvs,
    load_jobs,
    score_matrix,
    skill_matrix,
    summarize,
)
from ml.evaluate_job_classification import VIETJOBS_DIR, find_vietjobs_file, read_vietjobs


# Phải trùng với FORMAT_VERSION trong app/score_weights.py.
FORMAT_VERSION = score_weights.FORMAT_VERSION

REPORT_PATH = config.BACKEND_DIR.parent / "docs" / "score-weights-results.md"

# Các trọng số ngữ nghĩa được thử. Trọng số kỹ năng là phần còn lại.
MIN_WEIGHT = 0.1
WEIGHT_STEP = 0.05

# Mức AUC trên nửa kiểm tra mà trọng số học được phải hơn tỉ lệ mặc định.
MIN_GAIN = 0.002

# Hai AUC chênh nhau ít hơn mức này coi là hòa.
TIE_TOLERANCE = 1e-4

# Phần CV dùng để chọn trọng số, phần còn lại để kiểm tra.
LEARN_SHARE = 0.5


# Các trọng số ngữ nghĩa được thử, từ MIN_WEIGHT đến 1 - MIN_WEIGHT.
# max_semantic giới hạn trọng số ngữ nghĩa lớn nhất, để điểm kỹ năng còn ảnh hưởng
# thật khi dữ liệu nghiêng hẳn về phía ngữ nghĩa.
def candidate_weights(max_semantic: float | None = None) -> list[float]:
    upper = 1 - MIN_WEIGHT if max_semantic is None else min(max_semantic, 1 - MIN_WEIGHT)

    if upper < MIN_WEIGHT:
        raise ValueError(f"Trọng số ngữ nghĩa tối đa phải từ {MIN_WEIGHT:.0%} trở lên.")

    steps = int(round((upper - MIN_WEIGHT) / WEIGHT_STEP))

    return [round(MIN_WEIGHT + index * WEIGHT_STEP, 4) for index in range(steps + 1)]


# Điểm tổng thang 0 đến 100 với một trọng số ngữ nghĩa, cùng công thức
# app/matching.py: tin không nêu kỹ năng nào thì lấy trọn điểm ngữ nghĩa.
def overall_for_weight(
    semantic: np.ndarray,
    skills: np.ndarray,
    has_skills: np.ndarray,
    semantic_weight: float,
) -> np.ndarray:
    combined = semantic * semantic_weight + skills * 100 * (1 - semantic_weight)

    return np.where(has_skills[None, :], combined, semantic)


# Chia CV thành nửa học và nửa kiểm tra, mỗi ngành chia riêng để cả hai nửa đều
# có đủ ngành. Hạt giống cố định nên chạy lại ra cùng kết quả.
def split_indexes(
    cvs: list[dict[str, str]],
    learn_share: float = LEARN_SHARE,
    seed: int = RANDOM_SEED,
) -> tuple[list[int], list[int]]:
    by_label: dict[str, list[int]] = defaultdict(list)

    for index, cv in enumerate(cvs):
        by_label[cv["label"]].append(index)

    generator = random.Random(seed)
    learn: list[int] = []
    check: list[int] = []

    for label in sorted(by_label):
        indexes = by_label[label]
        generator.shuffle(indexes)

        # Ngành chỉ có một CV thì để vào nửa học.
        cut = max(1, int(round(len(indexes) * learn_share)))
        learn.extend(indexes[:cut])
        check.extend(indexes[cut:])

    return sorted(learn), sorted(check)


# Chỉ số của từng trọng số trên một nhóm CV. Trả về danh sách theo thứ tự
# trọng số; CV không đo được (không có tin cùng ngành hoặc khác ngành) bị bỏ qua.
def evaluate_weights(
    semantic: np.ndarray,
    skills: np.ndarray,
    has_skills: np.ndarray,
    cvs: list[dict[str, str]],
    jobs: list[dict[str, str]],
    indexes: list[int],
    weights: list[float],
) -> list[dict[str, float]]:
    rows: list[dict[str, float]] = []

    for semantic_weight in weights:
        matrix = overall_for_weight(semantic, skills, has_skills, semantic_weight)
        summary = summarize(matrix, cvs, jobs, indexes)

        if summary is None:
            continue

        rows.append({
            "semantic_weight": semantic_weight,
            "auc": float(summary["auc"]),
            "mrr": float(summary["reciprocal_rank"]),
            "p_at_n": float(summary["precision_at_n"]),
            "gap": float(summary["gap"]),
            "cv_count": int(summary["cv_count"]),
        })

    return rows


# Chọn trọng số tốt nhất: AUC cao nhất; hòa thì MRR cao hơn; vẫn hòa thì trọng số
# gần tỉ lệ mặc định hơn.
def pick_best(rows: list[dict[str, float]]) -> dict[str, float]:
    best_auc = max(row["auc"] for row in rows)
    tied = [row for row in rows if best_auc - row["auc"] <= TIE_TOLERANCE]

    return min(
        tied,
        key=lambda row: (
            -round(row["mrr"], 4),
            abs(row["semantic_weight"] - score_weights.DEFAULT_SEMANTIC_WEIGHT),
        ),
    )


# Quyết định cuối cùng: dùng trọng số học được nếu trên nửa kiểm tra nó hơn tỉ lệ
# mặc định đủ MIN_GAIN, không thì giữ mặc định. check_default và check_learned là
# chỉ số trên nửa kiểm tra của tỉ lệ mặc định và của trọng số học được.
def decide(
    learned_weight: float,
    check_default: dict[str, float],
    check_learned: dict[str, float],
) -> tuple[float, bool]:
    gain = check_learned["auc"] - check_default["auc"]

    if gain >= MIN_GAIN:
        return learned_weight, True

    return score_weights.DEFAULT_SEMANTIC_WEIGHT, False


def find_row(rows: list[dict[str, float]], semantic_weight: float) -> dict[str, float]:
    return min(rows, key=lambda row: abs(row["semantic_weight"] - semantic_weight))


# ---- Báo cáo ----


def ratio(value: float) -> str:
    return f"{value:.3f}"


def percent(value: float) -> str:
    return f"{value * 100:.1f}%"


def weight_table(rows: list[dict[str, float]]) -> list[str]:
    lines = [
        "| Trọng số ngữ nghĩa | Trọng số kỹ năng | AUC | MRR | P@10 |",
        "|---:|---:|---:|---:|---:|",
    ]

    for row in rows:
        semantic = row["semantic_weight"]
        lines.append(
            f"| {semantic:.0%} | {1 - semantic:.0%} | {ratio(row['auc'])} "
            f"| {ratio(row['mrr'])} | {percent(row['p_at_n'])} |"
        )

    return lines


def build_report(result: dict[str, object]) -> str:
    meta = result["meta"]
    default = score_weights.DEFAULT_SEMANTIC_WEIGHT
    chosen = result["semantic_weight"]

    lines = [
        "# Trọng số điểm ngữ nghĩa và điểm kỹ năng",
        "",
        "Tài liệu do `ml/learn_score_weights.py` tạo ra, chỉ gồm số liệu, không có nội dung CV.",
        "",
        f"- Thời điểm chạy: {meta['created_at']}",
        f"- Mô hình embedding: `{meta['embedding_model']}`",
        f"- Số tin: {meta['job_count']}; số CV: {meta['cv_count']} "
        f"({meta['learn_cv_count']} để chọn trọng số, {meta['check_cv_count']} để kiểm tra)",
        f"- Trọng số ngữ nghĩa thử từ {MIN_WEIGHT:.0%} đến {result['max_semantic_weight']:.0%}, bước {WEIGHT_STEP:.0%}",
        "",
        "Điểm tổng = trọng số ngữ nghĩa * điểm ngữ nghĩa + trọng số kỹ năng * điểm kỹ năng "
        "(tin không nêu kỹ năng nào thì lấy trọn điểm ngữ nghĩa). Tin \"cùng ngành\" là tin "
        "có nhóm nghề chứa ngành của CV. AUC là xác suất một tin cùng ngành được điểm cao hơn "
        "một tin khác ngành (0,5 là đoán mò, 1 là luôn đúng).",
        "",
        "## Kết luận",
        "",
        f"- Trọng số học được trên nửa chọn: **{result['learned_weight']:.0%} ngữ nghĩa / "
        f"{1 - result['learned_weight']:.0%} kỹ năng**.",
        f"- Trên nửa kiểm tra, AUC {ratio(result['check_learned']['auc'])} so với "
        f"{ratio(result['check_default']['auc'])} của tỉ lệ mặc định {default:.0%}/{1 - default:.0%} "
        f"(chênh {result['check_learned']['auc'] - result['check_default']['auc']:+.3f}, "
        f"cần ít nhất {MIN_GAIN:+.3f}).",
    ]

    if result["use_learned"]:
        lines.append(
            f"- **Áp dụng {chosen:.0%} ngữ nghĩa / {1 - chosen:.0%} kỹ năng** "
            "(ghi vào `backend/models/score_weights.json`)."
        )
    else:
        lines.append(
            f"- Chênh lệch chưa đủ nên **giữ tỉ lệ mặc định {default:.0%}/{1 - default:.0%}**."
        )

    lines += [
        "",
        "## Nửa chọn trọng số",
        "",
        *weight_table(result["learn_rows"]),
        "",
        "## Nửa kiểm tra",
        "",
        *weight_table(result["check_rows"]),
    ]

    for group, rows in result["check_by_group"].items():
        default_row, learned_row = rows["default"], rows["learned"]
        lines += [
            "",
            f"### Nửa kiểm tra: {GROUP_NAMES[group]} ({default_row['cv_count']} CV)",
            "",
            "| Trọng số ngữ nghĩa | AUC | MRR | P@10 |",
            "|---:|---:|---:|---:|",
            f"| {default:.0%} (mặc định) | {ratio(default_row['auc'])} | {ratio(default_row['mrr'])} "
            f"| {percent(default_row['p_at_n'])} |",
            f"| {result['learned_weight']:.0%} (học được) | {ratio(learned_row['auc'])} | "
            f"{ratio(learned_row['mrr'])} | {percent(learned_row['p_at_n'])} |",
        ]

    lines += [
        "",
        "## Giới hạn",
        "",
        "- Nhãn \"cùng ngành\" là nhãn thô (nhóm nghề của tin so với ngành của CV), không phải đánh "
        "giá của người tuyển dụng, nên trọng số học được tối ưu cho việc phân biệt ngành chứ không "
        "phải cho mức phù hợp chi tiết trong cùng ngành.",
        "- Văn bản CV trong tập dữ liệu đã được gộp dòng, phần trích xuất có thể nhận ít kỹ năng hơn "
        "khi đọc CV gốc, nên điểm kỹ năng ở đây có thể thấp hơn thực tế.",
        "- Điểm tổng đổi nên các ngưỡng 80/60/40 (`SCORE_LEVELS`, `SCORE_THRESHOLDS`) có thể cần xem lại "
        "bằng `ml.compare_semantic_scoring`.",
    ]

    return "\n".join(lines) + "\n"


# ---- Chạy ----


def write_weights(path: Path, result: dict[str, object]) -> None:
    semantic_weight = float(result["semantic_weight"])
    meta = result["meta"]

    payload = {
        "format_version": FORMAT_VERSION,
        "semantic_weight": round(semantic_weight, 4),
        "skill_weight": round(1 - semantic_weight, 4),
        "embedding_model": meta["embedding_model"],
        "learned": bool(result["use_learned"]),
        "learned_semantic_weight": round(float(result["learned_weight"]), 4),
        "check_auc": round(float(result["check_learned"]["auc"]), 4),
        "check_auc_default": round(float(result["check_default"]["auc"]), 4),
        "created_at": meta["created_at"],
    }

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


# Học trọng số từ các ma trận điểm đã tính. Tách riêng để kiểm thử không cần mô
# hình embedding hay dữ liệu thật.
def learn(
    semantic: np.ndarray,
    skills: np.ndarray,
    has_skills: np.ndarray,
    cvs: list[dict[str, str]],
    jobs: list[dict[str, str]],
    max_semantic: float | None = None,
) -> dict[str, object]:
    learn_indexes, check_indexes = split_indexes(cvs)
    grid = candidate_weights(max_semantic)
    default = score_weights.DEFAULT_SEMANTIC_WEIGHT

    learn_rows = evaluate_weights(semantic, skills, has_skills, cvs, jobs, learn_indexes, grid)
    check_rows = evaluate_weights(semantic, skills, has_skills, cvs, jobs, check_indexes, grid)

    if not learn_rows or not check_rows:
        raise ValueError("Không đủ CV đo được để chia thành nửa chọn và nửa kiểm tra.")

    learned_weight = pick_best(learn_rows)["semantic_weight"]
    check_learned = find_row(check_rows, learned_weight)
    check_default = find_row(check_rows, default)
    semantic_weight, use_learned = decide(learned_weight, check_default, check_learned)

    check_by_group: dict[str, dict[str, dict[str, float]]] = {}

    for group in GROUP_NAMES:
        indexes = [index for index in check_indexes if cvs[index]["group"] == group]

        if not indexes:
            continue

        rows = evaluate_weights(
            semantic, skills, has_skills, cvs, jobs, indexes, [default, learned_weight]
        )

        if len(rows) == 2:
            check_by_group[group] = {"default": rows[0], "learned": rows[1]}

    return {
        "semantic_weight": semantic_weight,
        "max_semantic_weight": grid[-1],
        "learned_weight": learned_weight,
        "use_learned": use_learned,
        "learn_rows": learn_rows,
        "check_rows": check_rows,
        "check_learned": check_learned,
        "check_default": check_default,
        "check_by_group": check_by_group,
        "learn_cv_count": len(learn_indexes),
        "check_cv_count": len(check_indexes),
    }


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Học tỉ lệ điểm ngữ nghĩa và điểm kỹ năng.")
    parser.add_argument("--file", type=Path, default=None, help="Đường dẫn file CSV của VietJobs.")
    parser.add_argument("--cvs-per-label", type=int, default=DEFAULT_CVS_PER_LABEL, help="Số CV tiếng Anh mỗi ngành.")
    parser.add_argument("--jobs-per-domain", type=int, default=DEFAULT_JOBS_PER_DOMAIN, help="Số tin mỗi nhóm nghề.")
    parser.add_argument("--no-vi", action="store_true", help="Không dùng CV tiếng Việt tự thu.")
    parser.add_argument(
        "--max-semantic-weight",
        type=float,
        default=None,
        help="Trọng số ngữ nghĩa lớn nhất được thử (ví dụ 0.8), mặc định 0.9.",
    )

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
    model_name = industry_features.get_chunked_model_name()

    if model_name is None:
        print("Không dùng được mô hình embedding, không học được trọng số (trọng số chỉ có nghĩa với điểm từ vector).")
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
    print(f"{len(cvs)} CV, {len(jobs)} tin. Sinh vector...")

    cv_vectors = embed_new([cv["text"] for cv in cvs])
    job_vectors = embed_new([job["text"] for job in jobs])

    if cv_vectors is None or job_vectors is None:
        print("Sinh vector thất bại.")
        return 1

    semantic = score_matrix(cv_vectors, job_vectors)

    print("Đọc kỹ năng của CV và tin...")
    skills, has_skills = skill_matrix(cvs, jobs)

    try:
        result = learn(semantic, skills, has_skills, cvs, jobs, args.max_semantic_weight)
    except ValueError as error:
        print(error)
        return 1

    result["meta"] = {
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "embedding_model": model_name,
        "job_count": len(jobs),
        "cv_count": len(cvs),
        "learn_cv_count": result["learn_cv_count"],
        "check_cv_count": result["check_cv_count"],
    }

    write_weights(config.SCORE_WEIGHTS_PATH, result)
    REPORT_PATH.write_text(build_report(result), encoding="utf-8")

    chosen = result["semantic_weight"]
    print(
        f"\nHọc được {result['learned_weight']:.0%} ngữ nghĩa / {1 - result['learned_weight']:.0%} kỹ năng; "
        f"AUC nửa kiểm tra {result['check_learned']['auc']:.3f} "
        f"(mặc định {result['check_default']['auc']:.3f})."
    )
    print(
        f"Áp dụng: {chosen:.0%} ngữ nghĩa / {1 - chosen:.0%} kỹ năng"
        f"{'' if result['use_learned'] else ' (giữ mặc định, chênh lệch chưa đủ)'}."
    )
    print(f"File trọng số: {config.SCORE_WEIGHTS_PATH}")
    print(f"Báo cáo: {REPORT_PATH}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
