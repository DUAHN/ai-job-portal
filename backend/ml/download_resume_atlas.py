r"""Tải bộ dữ liệu ResumeAtlas từ Hugging Face về data/raw/resume_atlas.csv.

Chạy từ thư mục backend:

    .venv\Scripts\python.exe -m ml.download_resume_atlas
    .venv\Scripts\python.exe -m ml.download_resume_atlas --force   tải lại

Bộ dữ liệu: ahmedheakl/resume-atlas (giấy phép MIT), khoảng 54 MB, 13 nghìn
CV tiếng Anh thuộc 43 nhóm ngành. File tải về nằm trong data/ nên không bị
commit.
"""

import argparse
import shutil
import sys
import urllib.request
from pathlib import Path

from ml import dataset


# Thời gian chờ kết nối, tính bằng giây.
TIMEOUT_SECONDS = 60


# Tải url về đích qua file tạm rồi mới đổi tên, để lần tải dở không để lại
# file hỏng. Trả về số byte đã tải.
def download_file(url: str, destination: Path) -> int:
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(destination.suffix + ".part")

    try:
        with urllib.request.urlopen(url, timeout=TIMEOUT_SECONDS) as response:
            with temporary.open("wb") as file:
                shutil.copyfileobj(response, file)

        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)

    return destination.stat().st_size


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Tải bộ dữ liệu ResumeAtlas")
    parser.add_argument(
        "--force",
        action="store_true",
        help="tải lại dù file đã có",
    )
    args = parser.parse_args(argv)

    destination = dataset.RESUME_ATLAS_FILE

    if destination.is_file() and not args.force:
        print(f"Đã có {destination.name}, bỏ qua. Dùng --force để tải lại.")
        return 0

    print(f"Đang tải {dataset.RESUME_ATLAS_URL} ...")

    try:
        size = download_file(dataset.RESUME_ATLAS_URL, destination)
    except OSError as error:
        print(f"Không tải được: {error}")
        return 1

    try:
        rows = dataset.read_resume_atlas_rows(destination)
    except ValueError as error:
        destination.unlink(missing_ok=True)
        print(error)
        return 1

    print(f"Đã tải {size / 1_000_000:.1f} MB, {len(rows)} dòng, lưu ở {destination}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
