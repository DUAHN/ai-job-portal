"""Đánh giá chất lượng OCR trên tập CV tiếng Việt.

Tập CV tiếng Việt (data/private/cvs/, danh sách trong data/private/labels.csv)
vốn có lớp văn bản, nên biết chính xác nội dung đúng. Script biến từng CV
thành PDF chỉ có ảnh, cho OCR đọc lại rồi so với văn bản gốc.

Hai điều kiện ảnh:

  ro-net   ảnh 200 dpi, sạch, giống PDF xuất từ ảnh chụp màn hình
  scan     ảnh 150 dpi, nghiêng 0,8 độ, nền xám, có nhiễu, nén JPEG mạnh,
           giống bản scan hoặc ảnh chụp chất lượng thường

Chỉ số:

  CER            tỉ lệ lỗi ký tự = khoảng cách Levenshtein / số ký tự gốc
  CER bỏ dấu     như trên nhưng bỏ dấu tiếng Việt và chữ hoa ở cả hai phía,
                 phần chênh với CER cho biết bao nhiêu lỗi chỉ là lỗi dấu
  WER            tỉ lệ lỗi từ, tính trên danh sách từ
  Kỹ năng giữ    tỉ lệ kỹ năng trích xuất từ văn bản gốc vẫn trích xuất được
                 từ văn bản OCR (app/cv_extract.py)
  Kỹ năng thừa   số kỹ năng OCR sinh ra mà văn bản gốc không có
  Thời gian      số giây OCR cho mỗi trang

Báo cáo chỉ chứa số liệu tổng hợp và mã vi-001, vi-002..., không chứa nội
dung hay tên file CV. Cách chạy, tại thư mục backend:

  .venv\\Scripts\\python.exe -m ml.evaluate_ocr
"""

import argparse
import json
import re
import statistics
import sys
import time
import unicodedata
from datetime import datetime
from pathlib import Path

import numpy as np
import pymupdf

from app import config, cv_ocr
from app.cv_extract import extract_from_text, normalize_for_match
from app.cv_text import normalize_text
from ml.dataset import VI_ALLOWED_SUFFIXES, VI_CV_DIR, VI_LABELS_FILE, read_vi_labels


OUTPUT_DIR = config.BACKEND_DIR / "data" / "ocr_eval"
RESULTS_PATH = OUTPUT_DIR / "results.json"
IMAGES_DIR = OUTPUT_DIR / "images"
REPORT_PATH = config.BACKEND_DIR.parent / "docs" / "ocr-results.md"

# Hạt giống cố định để ảnh "scan" giống nhau giữa các lần chạy.
RANDOM_SEED = 42

# Hai điều kiện ảnh. rotate tính bằng độ, noise là độ lệch chuẩn của nhiễu.
CONDITIONS = {
    "ro-net": {
        "label": "Ảnh rõ nét",
        "dpi": 200,
        "rotate": 0.0,
        "noise": 0.0,
        "jpg_quality": 85,
    },
    "scan": {
        "label": "Giả lập scan",
        "dpi": 150,
        "rotate": 0.8,
        "noise": 10.0,
        "jpg_quality": 60,
    },
}

# Bố cục khi vẽ CV dạng .txt thành trang A4.
PAGE_WIDTH, PAGE_HEIGHT = 595, 842
MARGIN = 56
FONT_SIZE = 11
LINE_HEIGHT = 15

# Font có đủ dấu tiếng Việt để vẽ CV dạng .txt, thử lần lượt.
FONT_CANDIDATES = (
    Path(r"C:\Windows\Fonts\arial.ttf"),
    Path(r"C:\Windows\Fonts\times.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    Path("/Library/Fonts/Arial.ttf"),
)

WHITESPACE_PATTERN = re.compile(r"\s+")


# ---- Chỉ số ----


# Khoảng cách Levenshtein giữa hai dãy (ký tự hoặc từ).
# Tính từng hàng bằng numpy: bước chèn liên tiếp trong một hàng được gom lại
# bằng phép lấy min tích lũy, nên chạy nhanh cả với CV vài nghìn ký tự.
def levenshtein(first, second) -> int:
    if len(first) < len(second):
        first, second = second, first

    if not second:
        return len(first)

    vocabulary: dict[object, int] = {}
    a = np.array([vocabulary.setdefault(x, len(vocabulary)) for x in first])
    b = np.array([vocabulary.setdefault(x, len(vocabulary)) for x in second])

    offsets = np.arange(len(b) + 1)
    previous = offsets.copy()

    for index, value in enumerate(a, start=1):
        cost = (b != value).astype(np.int64)
        current = np.empty_like(previous)
        current[0] = index
        current[1:] = np.minimum(previous[1:] + 1, previous[:-1] + cost)
        # current[j] = min(current[j], current[j-1] + 1) cho mọi j.
        current = np.minimum.accumulate(current - offsets) + offsets
        previous = current

    return int(previous[-1])


# Chuẩn hóa để so: Unicode NFC, gộp mọi khoảng trắng thành một dấu cách.
# Với một số font (ví dụ Arial trên Windows), PyMuPDF đọc dấu gạch nối thành
# ký tự gạch mềm (\xad), nên đổi lại thành "-" để không tính oan là lỗi OCR.
def normalize_for_score(text: str) -> str:
    text = unicodedata.normalize("NFC", text or "").replace("\u00ad", "-")

    return WHITESPACE_PATTERN.sub(" ", text).strip()


def error_rate(reference, hypothesis) -> float:
    if not reference:
        return 0.0 if not hypothesis else 1.0

    return levenshtein(reference, hypothesis) / len(reference)


def character_error_rate(reference: str, hypothesis: str) -> float:
    return error_rate(normalize_for_score(reference), normalize_for_score(hypothesis))


# CER sau khi bỏ dấu tiếng Việt và chữ hoa ở cả hai phía.
def accentless_error_rate(reference: str, hypothesis: str) -> float:
    return error_rate(
        normalize_for_match(normalize_for_score(reference)),
        normalize_for_match(normalize_for_score(hypothesis)),
    )


def word_error_rate(reference: str, hypothesis: str) -> float:
    return error_rate(
        normalize_for_score(reference).split(),
        normalize_for_score(hypothesis).split(),
    )


# So kỹ năng trích xuất từ văn bản gốc và từ văn bản OCR.
# Trả về (tỉ lệ kỹ năng gốc còn giữ được hoặc None nếu gốc không có kỹ năng,
# số kỹ năng gốc, số kỹ năng thừa do OCR sinh ra).
def compare_skills(reference: str, hypothesis: str) -> tuple[float | None, int, int]:
    reference_keys = {
        normalize_for_match(skill)
        for skill in extract_from_text(reference)["skills"]
    }
    hypothesis_keys = {
        normalize_for_match(skill)
        for skill in extract_from_text(hypothesis)["skills"]
    }

    extra = len(hypothesis_keys - reference_keys)

    if not reference_keys:
        return None, 0, extra

    kept = len(reference_keys & hypothesis_keys) / len(reference_keys)

    return kept, len(reference_keys), extra


# ---- Tạo PDF chỉ có ảnh ----


def find_font() -> Path | None:
    for path in FONT_CANDIDATES:
        if path.is_file():
            return path

    return None


# Cắt một dòng dài thành nhiều dòng vừa bề ngang trang.
def wrap_line(line: str, font, max_width: float) -> list[str]:
    words = line.split()

    if not words:
        return [""]

    lines: list[str] = []
    current = words[0]

    for word in words[1:]:
        candidate = f"{current} {word}"

        if font.text_length(candidate, fontsize=FONT_SIZE) <= max_width:
            current = candidate
        else:
            lines.append(current)
            current = word

    lines.append(current)

    return lines


# Vẽ văn bản thuần thành PDF có lớp chữ, tối đa max_pages trang.
# Trả về (PDF, văn bản thực sự đã vẽ) để văn bản gốc khớp với phần có trong ảnh.
def text_to_pdf(text: str, max_pages: int) -> tuple[pymupdf.Document, str]:
    font_path = find_font()
    font = pymupdf.Font(fontfile=str(font_path)) if font_path else pymupdf.Font("helv")
    usable_width = PAGE_WIDTH - 2 * MARGIN
    lines_per_page = int((PAGE_HEIGHT - 2 * MARGIN) / LINE_HEIGHT)

    wrapped: list[str] = []

    for line in text.splitlines():
        wrapped.extend(wrap_line(line, font, usable_width))

    wrapped = wrapped[: lines_per_page * max_pages]
    document = pymupdf.open()

    for start in range(0, max(len(wrapped), 1), lines_per_page):
        page = document.new_page(width=PAGE_WIDTH, height=PAGE_HEIGHT)

        if font_path:
            page.insert_font(fontname="cvfont", fontfile=str(font_path))

        for row, line in enumerate(wrapped[start:start + lines_per_page]):
            page.insert_text(
                (MARGIN, MARGIN + FONT_SIZE + row * LINE_HEIGHT),
                line,
                fontname="cvfont" if font_path else "helv",
                fontsize=FONT_SIZE,
            )

    return document, "\n".join(wrapped)


# Chụp một trang thành ảnh JPEG theo điều kiện cho trước.
def render_page(page, condition: dict, rng: np.random.Generator) -> bytes:
    zoom = condition["dpi"] / 72
    matrix = pymupdf.Matrix(zoom, zoom).prerotate(condition["rotate"])
    pixmap = page.get_pixmap(matrix=matrix, colorspace=pymupdf.csGRAY, alpha=False)

    if condition["noise"] > 0:
        pixels = np.frombuffer(pixmap.samples, dtype=np.uint8)
        pixels = pixels.reshape(pixmap.height, pixmap.stride)[:, : pixmap.width]
        # Nền giấy hơi xám cộng nhiễu hạt như máy scan.
        noisy = pixels.astype(np.float32) * 0.9 + 18
        noisy += rng.normal(0, condition["noise"], noisy.shape)
        pixels = np.clip(noisy, 0, 255).astype(np.uint8)
        pixmap = pymupdf.Pixmap(
            pymupdf.csGRAY,
            pixmap.width,
            pixmap.height,
            pixels.tobytes(),
            False,
        )

    return pixmap.tobytes("jpg", jpg_quality=condition["jpg_quality"])


# Tạo PDF chỉ có ảnh từ các trang đầu của một PDF có chữ.
def build_image_pdf(
    source: pymupdf.Document,
    condition: dict,
    rng: np.random.Generator,
    max_pages: int,
) -> pymupdf.Document:
    output = pymupdf.open()

    for page in list(source)[:max_pages]:
        image = render_page(page, condition, rng)
        new_page = output.new_page(width=page.rect.width, height=page.rect.height)
        new_page.insert_image(new_page.rect, stream=image)

    return output


# ---- Đọc tập CV ----


# Mở một CV thành (PDF có chữ, văn bản gốc của các trang sẽ được OCR).
# Trả về None nếu CV không có lớp văn bản.
def load_source(path: Path, max_pages: int) -> tuple[pymupdf.Document, str] | None:
    if path.suffix.lower() == ".txt":
        text = path.read_text(encoding="utf-8", errors="ignore")

        if not text.strip():
            return None

        return text_to_pdf(text, max_pages)

    document = pymupdf.open(path)
    text = normalize_text("\n".join(page.get_text() for page in list(document)[:max_pages]))

    if not text:
        document.close()
        return None

    return document, text


# Danh sách (mã, đường dẫn), mã vi-001, vi-002... đánh theo thứ tự tên file
# trong labels.csv để tên file (thường chứa họ tên) không xuất hiện trong báo cáo.
def list_cv_files(cv_dir: Path, labels_file: Path) -> tuple[list[tuple[str, Path]], list[str]]:
    labels, problems = read_vi_labels(labels_file)
    files: list[tuple[str, Path]] = []

    for file_name in sorted(labels):
        path = cv_dir / file_name

        if path.suffix.lower() not in VI_ALLOWED_SUFFIXES or not path.is_file():
            problems.append(f"{file_name}: bỏ qua vì không đúng loại hoặc không tìm thấy")
            continue

        files.append((f"vi-{len(files) + 1:03d}", path))

    return files, problems


# ---- Chạy đánh giá ----


def evaluate_one(
    cv_id: str,
    path: Path,
    rng: np.random.Generator,
    save_images: bool = False,
) -> list[dict[str, object]] | None:
    loaded = load_source(path, config.OCR_MAX_PAGES)

    if loaded is None:
        return None

    source, reference = loaded
    rows: list[dict[str, object]] = []

    try:
        for name, condition in CONDITIONS.items():
            image_pdf = build_image_pdf(source, condition, rng, config.OCR_MAX_PAGES)

            if save_images:
                IMAGES_DIR.mkdir(parents=True, exist_ok=True)
                image_pdf.save(IMAGES_DIR / f"{cv_id}-{name}.pdf")

            started = time.perf_counter()
            hypothesis = normalize_text(cv_ocr.ocr_document(image_pdf))
            seconds = time.perf_counter() - started
            pages = max(image_pdf.page_count, 1)
            image_pdf.close()

            kept, skill_count, extra = compare_skills(reference, hypothesis)
            rows.append({
                "id": cv_id,
                "condition": name,
                "pages": pages,
                "reference_chars": len(normalize_for_score(reference)),
                "cer": character_error_rate(reference, hypothesis),
                "cer_accentless": accentless_error_rate(reference, hypothesis),
                "wer": word_error_rate(reference, hypothesis),
                "skills_kept": kept,
                "reference_skills": skill_count,
                "extra_skills": extra,
                "seconds_per_page": seconds / pages,
                "read": bool(hypothesis),
            })
    finally:
        source.close()

    return rows


def mean(values: list[float]) -> float | None:
    return statistics.fmean(values) if values else None


def summarize(rows: list[dict[str, object]]) -> dict[str, dict[str, object]]:
    summary: dict[str, dict[str, object]] = {}

    for name in CONDITIONS:
        group = [row for row in rows if row["condition"] == name]
        kept = [row["skills_kept"] for row in group if row["skills_kept"] is not None]
        summary[name] = {
            "cvs": len(group),
            "pages": sum(row["pages"] for row in group),
            "read": sum(1 for row in group if row["read"]),
            "cer_mean": mean([row["cer"] for row in group]),
            "cer_median": statistics.median([row["cer"] for row in group]) if group else None,
            "cer_accentless_mean": mean([row["cer_accentless"] for row in group]),
            "wer_mean": mean([row["wer"] for row in group]),
            "skills_kept_mean": mean(kept),
            "extra_skills_mean": mean([row["extra_skills"] for row in group]),
            "seconds_per_page_mean": mean([row["seconds_per_page"] for row in group]),
        }

    return summary


def evaluate(
    files: list[tuple[str, Path]],
    save_images: bool = False,
    log=print,
) -> tuple[list[dict[str, object]], list[str]]:
    rng = np.random.default_rng(RANDOM_SEED)
    rows: list[dict[str, object]] = []
    skipped: list[str] = []

    for position, (cv_id, path) in enumerate(files, start=1):
        log(f"[{position}/{len(files)}] {cv_id}")
        result = evaluate_one(cv_id, path, rng, save_images)

        if result is None:
            skipped.append(cv_id)
            continue

        rows.extend(result)

    return rows, skipped


# ---- Báo cáo ----


def percent(value: float | None) -> str:
    return "—" if value is None else f"{value * 100:.1f}%"


def number(value: float | None, digits: int = 2) -> str:
    return "—" if value is None else f"{value:.{digits}f}"


def build_meta(total_files: int) -> dict[str, object]:
    return {
        "evaluated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "language": config.OCR_LANGUAGE,
        "ocr_dpi": config.OCR_DPI,
        "max_pages": config.OCR_MAX_PAGES,
        "pymupdf": pymupdf.VersionBind,
        "python": sys.version.split()[0],
        "total_files": total_files,
    }


def build_report(meta: dict, rows: list[dict[str, object]], skipped: list[str]) -> str:
    summary = summarize(rows)
    lines = [
        "# Kết quả đánh giá OCR trên CV tiếng Việt",
        "",
        "File này do script `backend/ml/evaluate_ocr.py` tự tạo. Không sửa tay; "
        "chạy lại script để cập nhật. Báo cáo chỉ chứa số liệu tổng hợp, không "
        "chứa nội dung CV.",
        "",
        "## Cấu hình",
        "",
        "| Mục | Giá trị |",
        "| --- | --- |",
        f"| Thời điểm chạy | {meta['evaluated_at']} |",
        f"| Ngôn ngữ Tesseract | `{meta['language']}` |",
        f"| Độ phân giải OCR | {meta['ocr_dpi']} dpi |",
        f"| Số trang đầu được đọc | tối đa {meta['max_pages']} |",
        f"| PyMuPDF / Python | {meta['pymupdf']} / {meta['python']} |",
        f"| Số CV trong danh sách | {meta['total_files']} |",
        f"| Số CV bỏ qua (không có lớp văn bản để làm gốc) | {len(skipped)} |",
        "",
        "Mỗi CV được chụp thành PDF chỉ có ảnh theo hai điều kiện rồi đọc lại bằng "
        "OCR của hệ thống (`app/cv_ocr.py`):",
        "",
        "| Điều kiện | Độ phân giải ảnh | Nghiêng | Nhiễu | Chất lượng JPEG |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]

    for condition in CONDITIONS.values():
        lines.append(
            f"| {condition['label']} | {condition['dpi']} dpi | "
            f"{condition['rotate']:g}° | {condition['noise']:g} | {condition['jpg_quality']} |"
        )

    lines += [
        "",
        "## Kết quả tổng hợp",
        "",
        "| Chỉ số | " + " | ".join(c["label"] for c in CONDITIONS.values()) + " |",
        "| --- |" + " ---: |" * len(CONDITIONS),
    ]

    metrics = [
        ("Số CV / số trang", lambda s: f"{s['cvs']} / {s['pages']}"),
        ("CV đọc ra được chữ", lambda s: f"{s['read']}/{s['cvs']}"),
        ("CER trung bình", lambda s: percent(s["cer_mean"])),
        ("CER trung vị", lambda s: percent(s["cer_median"])),
        ("CER khi bỏ dấu", lambda s: percent(s["cer_accentless_mean"])),
        ("WER trung bình", lambda s: percent(s["wer_mean"])),
        ("Kỹ năng gốc còn trích xuất được", lambda s: percent(s["skills_kept_mean"])),
        ("Kỹ năng thừa trung bình mỗi CV", lambda s: number(s["extra_skills_mean"], 1)),
        ("Thời gian OCR mỗi trang", lambda s: f"{number(s['seconds_per_page_mean'])} giây"),
    ]

    for title, render in metrics:
        lines.append(
            f"| {title} | " + " | ".join(render(summary[name]) for name in CONDITIONS) + " |"
        )

    lines += [
        "",
        "Cách đọc: CER và WER càng thấp càng tốt. Phần chênh giữa CER và CER khi "
        "bỏ dấu là phần lỗi chỉ nằm ở dấu tiếng Việt hoặc chữ hoa. Kỹ năng gốc là "
        "các kỹ năng `app/cv_extract.py` trích xuất được từ văn bản gốc.",
        "",
        "## Kết quả từng CV",
        "",
        "| Mã | Điều kiện | Trang | CER | CER bỏ dấu | WER | Kỹ năng giữ | Kỹ năng thừa |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    for row in rows:
        lines.append(
            f"| {row['id']} | {CONDITIONS[row['condition']]['label']} | {row['pages']} | "
            f"{percent(row['cer'])} | {percent(row['cer_accentless'])} | "
            f"{percent(row['wer'])} | {percent(row['skills_kept'])} | {row['extra_skills']} |"
        )

    lines += [
        "",
        "## Giới hạn",
        "",
        "- Ảnh được tạo từ PDF có chữ nên sạch hơn ảnh chụp thật (không có bóng, "
        "nếp gấp, phối cảnh). Điều kiện “giả lập scan” chỉ mô phỏng một phần.",
        "- Tập CV tiếng Việt là CV tổng hợp, bố cục đơn giản, chủ yếu một cột.",
        "- CER và WER tính trên toàn văn, nên thứ tự dòng bị đảo (ví dụ CV hai cột) "
        "cũng bị tính là lỗi.",
        "",
    ]

    return "\n".join(lines)


def save_results(meta: dict, rows: list[dict[str, object]], skipped: list[str]) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_PATH.write_text(
        json.dumps({"meta": meta, "rows": rows, "skipped": skipped}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def write_report(text: str, path: Path | None = None) -> None:
    target = path or REPORT_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Đánh giá OCR trên tập CV tiếng Việt.")
    parser.add_argument("--limit", type=int, default=None, help="Chỉ chạy N CV đầu tiên để thử nhanh.")
    parser.add_argument(
        "--save-images",
        action="store_true",
        help="Lưu các PDF ảnh đã tạo vào data/ocr_eval/images để xem lại.",
    )

    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    if not cv_ocr.is_available():
        print(
            "OCR chưa dùng được. Kiểm tra đã cài Tesseract kèm các ngôn ngữ "
            f"'{config.OCR_LANGUAGE}' và OCR_ENABLED=1 (xem docs/ocr.md)."
        )
        return 1

    if not VI_LABELS_FILE.is_file():
        print(f"Chưa có {VI_LABELS_FILE}. Xem backend/data/README.md.")
        return 1

    files, problems = list_cv_files(VI_CV_DIR, VI_LABELS_FILE)

    for problem in problems:
        print(f"Cảnh báo: {problem}")

    if args.limit:
        files = files[: args.limit]

    if not files:
        print("Không có CV nào để đánh giá.")
        return 1

    if "vie" not in cv_ocr.required_languages():
        print("Cảnh báo: OCR_LANGUAGE không có 'vie', chữ có dấu sẽ bị đọc sai.")

    print(f"Đánh giá OCR trên {len(files)} CV, ngôn ngữ {config.OCR_LANGUAGE}...")

    rows, skipped = evaluate(files, save_images=args.save_images)
    meta = build_meta(len(files))
    save_results(meta, rows, skipped)
    write_report(build_report(meta, rows, skipped))

    summary = summarize(rows)
    print()

    for name, condition in CONDITIONS.items():
        item = summary[name]
        print(
            f"{condition['label']}: CER {percent(item['cer_mean'])}, "
            f"WER {percent(item['wer_mean'])}, "
            f"kỹ năng giữ {percent(item['skills_kept_mean'])}, "
            f"{number(item['seconds_per_page_mean'])} giây/trang"
        )

    print(f"Báo cáo: {REPORT_PATH}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
