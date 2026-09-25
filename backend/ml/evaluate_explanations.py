"""Đánh giá chất lượng lời giải thích do LLM viết.

Chạy từ thư mục backend:

    .venv\\Scripts\\python.exe -m ml.evaluate_explanations
        Gọi LLM thật cho các cặp CV và tin tổng hợp trong
        ml/explanation_cases.json, kiểm tra tự động, rồi ghi:
        - backend/data/explanation_eval/results.json   kết quả chi tiết
        - backend/data/explanation_eval/review.csv     bảng để chấm tay
        - docs/llm-explanation-results.md             báo cáo tổng hợp

    .venv\\Scripts\\python.exe -m ml.evaluate_explanations --report-only
        Không gọi LLM. Đọc lại results.json và điểm chấm tay trong review.csv
        rồi viết lại báo cáo.

Toàn bộ dữ liệu đánh giá là dữ liệu giả, không dùng CV thật.
"""

import argparse
import csv
import json
import sys
import time
import unicodedata
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

from app import config, llm_client, match_explanation
from ml.explanation_checks import MAX_SENTENCES, MIN_SENTENCES, check_explanation


CASES_PATH = config.BACKEND_DIR / "ml" / "explanation_cases.json"
OUTPUT_DIR = config.BACKEND_DIR / "data" / "explanation_eval"
RESULTS_PATH = OUTPUT_DIR / "results.json"
REVIEW_PATH = OUTPUT_DIR / "review.csv"
REPORT_PATH = config.BACKEND_DIR.parent / "docs" / "llm-explanation-results.md"

# Nghỉ giữa hai lần gọi để không vượt giới hạn số lượt gọi mỗi phút của
# gói miễn phí.
DEFAULT_DELAY_SECONDS = 4.0
DEFAULT_RETRIES = 2

# Ba tiêu chí chấm tay, thang 1 đến 5.
REVIEW_CRITERIA: dict[str, str] = {
    "dung_du_lieu": "Đúng dữ liệu",
    "huu_ich": "Hữu ích",
    "de_hieu": "Dễ hiểu",
}

REVIEW_COLUMNS = [
    "ma",
    "tinh_huong",
    "diem_tong",
    "ky_nang_khop",
    "ky_nang_thieu",
    "loi_giai_thich",
    *REVIEW_CRITERIA,
    "ghi_chu",
]

# Số lời giải thích mẫu đưa vào báo cáo.
SAMPLE_COUNT = 3

Generator = Callable[[str, str], str]


def load_cases(path: Path | None = None) -> list[dict[str, object]]:
    path = path or CASES_PATH

    with path.open(encoding="utf-8") as file:
        return list(json.load(file)["cases"])


# Làm sạch một ca giống hệt cách hệ thống làm với CV thật trước khi gửi LLM.
def build_case_input(case: dict[str, object]) -> match_explanation.ExplanationInput:
    personal_values = list(case.get("personal_values") or [])

    return match_explanation.ExplanationInput(
        overall_score=float(case["overall_score"]),
        semantic_score=float(case["semantic_score"]),
        skill_score=float(case["skill_score"]),
        matched_skills=list(case.get("matched_skills") or []),
        missing_skills=list(case.get("missing_skills") or []),
        cv_industry=case.get("cv_industry"),
        job_industry=case.get("job_industry"),
        cv_summary=match_explanation.sanitize_text(
            case.get("cv_summary"),
            personal_values,
            match_explanation.MAX_SUMMARY_LENGTH,
        ),
        cv_positions=match_explanation.sanitize_items(
            list(case.get("cv_positions") or []),
            personal_values,
        ),
        cv_degrees=match_explanation.sanitize_items(
            list(case.get("cv_degrees") or []),
            personal_values,
        ),
        job_title=match_explanation.sanitize_text(
            case.get("job_title"),
            [],
            match_explanation.MAX_JOB_TITLE_LENGTH,
        ),
        job_requirements=match_explanation.sanitize_text(
            case.get("job_requirements"),
            [],
            match_explanation.MAX_JOB_REQUIREMENTS_LENGTH,
        ),
    )


# Sinh lời giải thích cho một ca, thử lại khi lỗi (thường do vượt giới hạn).
# Trả về lời giải thích đã làm sạch, thời gian chờ và lỗi cuối cùng nếu có.
def generate_for_case(
    case: dict[str, object],
    generate: Generator,
    retries: int,
    delay: float,
    sleep: Callable[[float], None],
) -> tuple[str | None, float, str | None]:
    user_prompt = match_explanation.build_user_prompt(build_case_input(case))
    personal_values = list(case.get("personal_values") or [])
    error: str | None = None

    for attempt in range(retries + 1):
        if attempt:
            sleep(delay * (attempt + 1))

        started = time.perf_counter()

        try:
            raw = generate(match_explanation.SYSTEM_PROMPT, user_prompt)
        except llm_client.LLMError as exc:
            error = str(exc)
            continue
        except Exception as exc:  # noqa: BLE001 - một ca lỗi không dừng cả lượt chạy
            error = f"Lỗi bất ngờ: {exc}"
            continue

        latency = time.perf_counter() - started
        text = match_explanation.clean_explanation(raw, personal_values)

        if text:
            return text, latency, None

        error = "Lời giải thích rỗng hoặc quá ngắn"

    return None, 0.0, error


# Chạy toàn bộ các ca và kiểm tra tự động từng lời giải thích.
def evaluate_cases(
    cases: list[dict[str, object]],
    generate: Generator = llm_client.generate_text,
    delay: float = DEFAULT_DELAY_SECONDS,
    retries: int = DEFAULT_RETRIES,
    sleep: Callable[[float], None] = time.sleep,
    log: Callable[[str], None] = print,
) -> list[dict[str, object]]:
    results: list[dict[str, object]] = []

    for index, case in enumerate(cases):
        if index:
            sleep(delay)

        text, latency, error = generate_for_case(
            case,
            generate,
            retries,
            delay,
            sleep,
        )
        check = check_explanation(text, case)

        results.append(
            {
                "id": case["id"],
                "situation": case.get("situation", ""),
                "overall_score": case["overall_score"],
                "semantic_score": case["semantic_score"],
                "skill_score": case["skill_score"],
                "matched_skills": case.get("matched_skills") or [],
                "missing_skills": case.get("missing_skills") or [],
                "explanation": text,
                "latency_seconds": round(latency, 2),
                "error": error,
                "check": check.to_dict(),
            }
        )

        issues = check.issues()
        status = "; ".join(issues) if issues else "đạt"
        log(f"{case['id']}: {status} ({latency:.1f}s)")

    return results


def rate(count: int, total: int) -> float:
    return round(count / total, 3) if total else 0.0


# Số liệu tổng hợp từ kết quả kiểm tra tự động.
def summarize(results: list[dict[str, object]]) -> dict[str, object]:
    generated = [row for row in results if row["check"]["generated"]]
    checks = [row["check"] for row in generated]
    total_generated = len(generated)

    with_missing = [row for row in generated if row["missing_skills"]]
    with_matched = [row for row in generated if row["matched_skills"]]
    latencies = [float(row["latency_seconds"]) for row in generated]

    matched_coverage = [
        len(row["check"]["matched_mentioned"]) / len(row["matched_skills"])
        for row in with_matched
    ]

    return {
        "total_cases": len(results),
        "generated": total_generated,
        "generated_rate": rate(total_generated, len(results)),
        "avg_latency_seconds": (
            round(sum(latencies) / len(latencies), 2) if latencies else 0.0
        ),
        "max_latency_seconds": round(max(latencies), 2) if latencies else 0.0,
        "avg_sentences": (
            round(sum(c["sentence_count"] for c in checks) / len(checks), 1)
            if checks
            else 0.0
        ),
        "avg_length_chars": (
            round(sum(c["length_chars"] for c in checks) / len(checks))
            if checks
            else 0
        ),
        "length_ok_rate": rate(
            sum(c["length_ok"] for c in checks),
            total_generated,
        ),
        "vietnamese_rate": rate(
            sum(c["is_vietnamese"] for c in checks),
            total_generated,
        ),
        "faithful_rate": rate(sum(c["faithful"] for c in checks), total_generated),
        "unsupported_skill_cases": sum(
            1 for c in checks if c["unsupported_skills"]
        ),
        "score_mismatch_cases": sum(1 for c in checks if not c["score_ok"]),
        "pii_leak_cases": sum(1 for c in checks if c["pii_leak"]),
        "missing_mentioned_rate": rate(
            sum(row["check"]["mentions_missing_ok"] for row in with_missing),
            len(with_missing),
        ),
        "matched_coverage": (
            round(sum(matched_coverage) / len(matched_coverage), 3)
            if matched_coverage
            else 0.0
        ),
    }


def save_results(
    results: list[dict[str, object]],
    meta: dict[str, object],
    path: Path | None = None,
) -> None:
    path = path or RESULTS_PATH
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8") as file:
        json.dump(
            {"meta": meta, "results": results},
            file,
            ensure_ascii=False,
            indent=2,
        )


def load_results(path: Path | None = None) -> tuple[dict, list[dict]]:
    path = path or RESULTS_PATH

    with path.open(encoding="utf-8") as file:
        data = json.load(file)

    return data["meta"], data["results"]


# Đọc file CSV chấm tay. Excel có thể lưu lại bằng dấu chấm phẩy hoặc bằng
# bảng mã Windows, nên thử lần lượt cho tới khi đọc được.
def read_review(path: Path | None = None) -> list[dict[str, str]]:
    path = path or REVIEW_PATH

    if not path.exists():
        return []

    raw = path.read_bytes()

    for encoding in ("utf-8-sig", "cp1258", "cp1252"):
        try:
            text = unicodedata.normalize("NFC", raw.decode(encoding))
        except UnicodeDecodeError:
            continue

        first_line = text.splitlines()[0] if text else ""
        delimiter = max(",;\t", key=first_line.count)

        return list(csv.DictReader(text.splitlines(), delimiter=delimiter))

    return []


def parse_rating(value: str | None) -> int | None:
    try:
        rating = int(float((value or "").strip().replace(",", ".")))
    except ValueError:
        return None

    return rating if 1 <= rating <= 5 else None


def has_ratings(rows: list[dict[str, str]]) -> bool:
    return any(
        parse_rating(row.get(column)) is not None
        for row in rows
        for column in REVIEW_CRITERIA
    )


# Điểm trung bình của từng tiêu chí chấm tay.
def summarize_review(rows: list[dict[str, str]]) -> dict[str, object]:
    averages: dict[str, float | None] = {}
    rated_ids: set[str] = set()

    for column in REVIEW_CRITERIA:
        ratings = []

        for row in rows:
            rating = parse_rating(row.get(column))

            if rating is not None:
                ratings.append(rating)
                rated_ids.add(row.get("ma", ""))

        averages[column] = (
            round(sum(ratings) / len(ratings), 2) if ratings else None
        )

    return {"rated_cases": len(rated_ids), "averages": averages}


# Ghi bảng chấm tay. Dùng UTF-8 có BOM để Excel hiện đúng tiếng Việt.
def write_review(
    results: list[dict[str, object]],
    path: Path | None = None,
) -> None:
    path = path or REVIEW_PATH
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=REVIEW_COLUMNS)
        writer.writeheader()

        for row in results:
            writer.writerow(
                {
                    "ma": row["id"],
                    "tinh_huong": row["situation"],
                    "diem_tong": row["overall_score"],
                    "ky_nang_khop": ", ".join(row["matched_skills"]),
                    "ky_nang_thieu": ", ".join(row["missing_skills"]),
                    "loi_giai_thich": row["explanation"] or "",
                    **{column: "" for column in REVIEW_CRITERIA},
                    "ghi_chu": "",
                }
            )


def percent(value: float) -> str:
    return f"{value * 100:.1f}%"


def build_meta(total_cases: int) -> dict[str, object]:
    host = urlparse(config.LLM_BASE_URL).hostname or config.LLM_BASE_URL

    return {
        "model": llm_client.model_label(),
        "provider_host": host,
        "explanation_version": match_explanation.EXPLANATION_VERSION,
        "temperature": config.LLM_TEMPERATURE,
        "evaluated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "total_cases": total_cases,
    }


# Viết báo cáo Markdown từ kết quả tự động và điểm chấm tay (nếu có).
def build_report(
    meta: dict[str, object],
    results: list[dict[str, object]],
    review_summary: dict[str, object] | None = None,
) -> str:
    summary = summarize(results)
    lines = [
        "# Kết quả đánh giá lời giải thích bằng LLM",
        "",
        "Tài liệu do script `ml/evaluate_explanations.py` tạo ra. Dữ liệu là "
        f"{summary['total_cases']} cặp CV và tin tuyển dụng tổng hợp trong "
        "`backend/ml/explanation_cases.json`, không có CV thật.",
        "",
        "## Cấu hình",
        "",
        "| Mục | Giá trị |",
        "| --- | --- |",
        f"| Mô hình | `{meta['model']}` |",
        f"| Dịch vụ | {meta['provider_host']} |",
        f"| Phiên bản cách sinh | `{meta['explanation_version']}` |",
        f"| Temperature | {meta['temperature']} |",
        f"| Thời điểm chạy | {meta['evaluated_at']} |",
        "",
        "## Kiểm tra tự động",
        "",
        "| Tiêu chí | Kết quả |",
        "| --- | --- |",
        (
            f"| Sinh thành công | {summary['generated']}/{summary['total_cases']}"
            f" ({percent(summary['generated_rate'])}) |"
        ),
        (
            f"| Bám dữ liệu (không bịa kỹ năng, không sai điểm, không lọt dữ "
            f"liệu cá nhân) | {percent(summary['faithful_rate'])} |"
        ),
        f"| Số ca nhắc kỹ năng ngoài dữ liệu | {summary['unsupported_skill_cases']} |",
        f"| Số ca nêu sai điểm | {summary['score_mismatch_cases']} |",
        f"| Số ca lọt thông tin cá nhân | {summary['pii_leak_cases']} |",
        (
            f"| Nhắc kỹ năng còn thiếu (trong các ca có kỹ năng thiếu) | "
            f"{percent(summary['missing_mentioned_rate'])} |"
        ),
        (
            f"| Tỉ lệ kỹ năng khớp được nhắc tới (trung bình) | "
            f"{percent(summary['matched_coverage'])} |"
        ),
        (
            f"| Đúng độ dài {MIN_SENTENCES}–{MAX_SENTENCES} câu | "
            f"{percent(summary['length_ok_rate'])} "
            f"(trung bình {summary['avg_sentences']} câu, "
            f"{summary['avg_length_chars']} ký tự) |"
        ),
        f"| Viết bằng tiếng Việt | {percent(summary['vietnamese_rate'])} |",
        (
            f"| Thời gian phản hồi | trung bình {summary['avg_latency_seconds']}s, "
            f"lâu nhất {summary['max_latency_seconds']}s |"
        ),
        "",
        "## Kết quả từng ca",
        "",
        "| Mã | Tình huống | Điểm | Số câu | Bám dữ liệu | Vấn đề |",
        "| --- | --- | --- | --- | --- | --- |",
    ]

    for row in results:
        check = row["check"]
        issues = "; ".join(check["issues"]) or "—"
        lines.append(
            f"| {row['id']} | {row['situation']} | {round(row['overall_score'])} "
            f"| {check['sentence_count']} | "
            f"{'Có' if check['faithful'] else 'Không'} | {issues} |"
        )

    lines += ["", "## Đánh giá thủ công", ""]

    if review_summary and review_summary["rated_cases"]:
        lines += [
            f"Số ca đã chấm: {review_summary['rated_cases']}. "
            "Thang điểm 1 (kém) đến 5 (tốt).",
            "",
            "| Tiêu chí | Điểm trung bình |",
            "| --- | --- |",
        ]

        for column, label in REVIEW_CRITERIA.items():
            value = review_summary["averages"][column]
            lines.append(f"| {label} | {value if value is not None else '—'} |")
    else:
        lines.append(
            "Chưa chấm. Mở `backend/data/explanation_eval/review.csv`, chấm ba "
            "cột theo thang 1–5, rồi chạy lại script với `--report-only`."
        )

    lines += [
        "",
        "Ý nghĩa ba tiêu chí:",
        "",
        "- Đúng dữ liệu: lời giải thích khớp với điểm và kỹ năng, không nói "
        "điều không có trong dữ liệu.",
        "- Hữu ích: giúp ứng viên hiểu vì sao có mức điểm đó và nên cải thiện gì.",
        "- Dễ hiểu: câu văn tự nhiên, ngắn gọn, đúng chính tả.",
        "",
        "## Lời giải thích mẫu",
        "",
    ]

    samples = [row for row in results if row["explanation"]][:SAMPLE_COUNT]

    for row in samples:
        lines += [
            f"**{row['id']} – {row['situation']}** "
            f"(điểm {round(row['overall_score'])}/100)",
            "",
            f"> {row['explanation']}",
            "",
        ]

    lines += [
        "## Giới hạn",
        "",
        "- Kiểm tra kỹ năng chỉ dựa trên từ điển kỹ năng của hệ thống, kỹ năng "
        "nằm ngoài từ điển không được phát hiện.",
        "- Dữ liệu là các ca tổng hợp, chưa phản ánh hết CV thực tế.",
        "- Kết quả có thể thay đổi giữa các lần chạy vì LLM không hoàn toàn "
        "tất định.",
        "",
    ]

    return "\n".join(lines)


def write_report(text: str, path: Path | None = None) -> None:
    path = path or REPORT_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Đánh giá chất lượng lời giải thích do LLM viết.",
    )
    parser.add_argument(
        "--report-only",
        action="store_true",
        help="Không gọi LLM, chỉ viết lại báo cáo từ kết quả đã có.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Chỉ chạy N ca đầu tiên, dùng để thử nhanh.",
    )
    parser.add_argument("--delay", type=float, default=DEFAULT_DELAY_SECONDS)
    parser.add_argument("--retries", type=int, default=DEFAULT_RETRIES)
    parser.add_argument(
        "--overwrite-review",
        action="store_true",
        help="Ghi đè review.csv dù đã có điểm chấm tay.",
    )

    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    if args.report_only:
        if not RESULTS_PATH.exists():
            print(f"Chưa có {RESULTS_PATH}. Hãy chạy đánh giá trước.")
            return 1

        meta, results = load_results()
        review_summary = summarize_review(read_review())
        write_report(build_report(meta, results, review_summary))
        print(f"Đã viết lại {REPORT_PATH}")
        print(f"Số ca đã chấm tay: {review_summary['rated_cases']}")
        return 0

    if not llm_client.is_configured():
        print("LLM chưa được cấu hình. Kiểm tra LLM_API_KEY trong backend/.env.")
        return 1

    cases = load_cases()

    if args.limit:
        cases = cases[: args.limit]

    print(f"Đánh giá {len(cases)} ca với mô hình {llm_client.model_label()}...")

    results = evaluate_cases(cases, delay=args.delay, retries=args.retries)
    meta = build_meta(len(results))
    save_results(results, meta)

    existing_review = read_review()

    if has_ratings(existing_review) and not args.overwrite_review:
        print(
            "review.csv đã có điểm chấm tay nên không ghi đè. "
            "Thêm --overwrite-review nếu muốn tạo bảng mới."
        )
    else:
        write_review(results)
        existing_review = []

    write_report(build_report(meta, results, summarize_review(existing_review)))

    summary = summarize(results)
    print()
    print(f"Sinh thành công: {summary['generated']}/{summary['total_cases']}")
    print(f"Bám dữ liệu: {percent(summary['faithful_rate'])}")
    print(f"Đúng độ dài: {percent(summary['length_ok_rate'])}")
    print(f"Thời gian trung bình: {summary['avg_latency_seconds']}s")
    print(f"Báo cáo: {REPORT_PATH}")
    print(f"Bảng chấm tay: {REVIEW_PATH}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
