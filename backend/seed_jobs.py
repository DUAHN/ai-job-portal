"""Nạp nhanh tin tuyển dụng mẫu từ bộ VietJobs vào database để thử hệ thống.

Mỗi nhóm nghề của VietJobs có một tài khoản nhà tuyển dụng mẫu riêng
(ntd-mau-<nhóm>@example.com, doanh nghiệp "Doanh nghiệp mẫu – <tên nhóm>").
Script lấy ngẫu nhiên một số tin mỗi nhóm và đăng dưới tài khoản đó.

Tin chỉ được lấy từ phần kiểm thử của mô hình nhóm nghề (cùng cách chia như
ml/train_job_classifier.py), để khi thử bộ lọc, mô hình không gặp lại đúng
tin nó đã học.

Cách dùng, chạy từ thư mục backend (cần VietJobs, xem backend/data/README.md):

    .venv\\Scripts\\python.exe seed_jobs.py
    .venv\\Scripts\\python.exe seed_jobs.py --per-domain 5
    .venv\\Scripts\\python.exe seed_jobs.py --remove

Chạy lại không tạo tin trùng. --remove xóa toàn bộ tài khoản mẫu cùng tin của
chúng. Chỉ dùng trên database thử nghiệm ở máy.
"""

import argparse
import random
import sys
import unicodedata
from pathlib import Path

from sqlalchemy import delete, select

from app.database import SessionLocal, create_database_tables
from app.job_domains import DOMAIN_NAMES, VIETJOBS_DOMAINS
from app.job_options import EMPLOYMENT_TYPES, JOB_LOCATIONS
from app.models import (
    EmployerProfile,
    Job,
    JobApplication,
    JobClassification,
    JobEmbedding,
    JobMatch,
    JobSkillSet,
    User,
    UserRole,
)
from app.security import hash_password
from ml import dataset
from ml.evaluate_job_classification import VIETJOBS_DIR, find_vietjobs_file, read_vietjobs
from ml.train_job_classifier import DEFAULT_PER_DOMAIN, build_records, cap_per_domain


DEFAULT_JOBS_PER_DOMAIN = 3
DEFAULT_PASSWORD = "matkhau123"
RANDOM_SEED = 42

EMAIL_PREFIX = "ntd-mau-"
EMAIL_DOMAIN = "@example.com"

MAX_TITLE_LENGTH = 200
MAX_TEXT_LENGTH = 10000

# Từ khóa (bỏ dấu) nhận ra địa điểm trong cột location của VietJobs.
LOCATION_KEYWORDS = {
    "ha noi": "Hà Nội",
    "ho chi minh": "TP. Hồ Chí Minh",
    "hcm": "TP. Hồ Chí Minh",
    "da nang": "Đà Nẵng",
    "hai phong": "Hải Phòng",
    "can tho": "Cần Thơ",
    "binh duong": "Bình Dương",
    "dong nai": "Đồng Nai",
    "khanh hoa": "Khánh Hòa",
    "bac ninh": "Bắc Ninh",
    "hue": "Thừa Thiên Huế",
    "remote": "Làm việc từ xa",
    "tu xa": "Làm việc từ xa",
}


def plain(text: str | None) -> str:
    lowered = (text or "").lower().replace("đ", "d")

    return "".join(
        character
        for character in unicodedata.normalize("NFD", lowered)
        if not unicodedata.combining(character)
    )


# Địa điểm trong danh sách cố định của hệ thống, None nếu không khớp.
def map_location(value: str | None) -> str | None:
    text = plain(value)

    for keyword, location in LOCATION_KEYWORDS.items():
        if keyword in text:
            assert location in JOB_LOCATIONS
            return location

    return None


# Loại hình trong danh sách cố định của hệ thống, None nếu không khớp.
def map_employment_type(value: str | None) -> str | None:
    text = plain(value)

    if "ban thoi gian" in text or "part" in text:
        result = "Bán thời gian"
    elif "toan thoi gian" in text or "full" in text:
        result = "Toàn thời gian"
    else:
        return None

    assert result in EMPLOYMENT_TYPES
    return result


def employer_email(domain: str) -> str:
    return f"{EMAIL_PREFIX}{domain.replace('_', '-')}{EMAIL_DOMAIN}"


# Chọn tin: chia tập giống hệt ml/train_job_classifier.py, chỉ lấy từ phần
# kiểm thử, rồi lấy ngẫu nhiên per_domain tin mỗi nhóm.
def pick_rows(
    rows: list[dict[str, str]],
    per_domain: int,
    training_cap: int = DEFAULT_PER_DOMAIN,
) -> list[tuple[str, dict[str, str]]]:
    records, _stats = build_records(rows)
    records = cap_per_domain(records, training_cap)
    _train, test = dataset.split_records(records)

    by_domain: dict[str, list[dict[str, str]]] = {}

    for record in sorted(test, key=lambda item: item["id"]):
        by_domain.setdefault(record["label"], []).append(record)

    generator = random.Random(RANDOM_SEED)
    picked: list[tuple[str, dict[str, str]]] = []

    for domain in sorted(by_domain):
        items = by_domain[domain]
        chosen = generator.sample(items, min(per_domain, len(items)))

        for record in chosen:
            row_index = int(record["id"].split("-", 1)[1]) - 1
            picked.append((domain, rows[row_index]))

    return picked


# Tài khoản và hồ sơ nhà tuyển dụng mẫu của một nhóm nghề, chưa có thì tạo.
def get_or_create_employer(database_session, domain: str, password_hash: str) -> EmployerProfile:
    email = employer_email(domain)
    user = database_session.scalar(select(User).where(User.email == email))

    if user is None:
        user = User(email=email, hashed_password=password_hash, role=UserRole.EMPLOYER.value)
        database_session.add(user)
        database_session.flush()

    profile = database_session.scalar(select(EmployerProfile).where(EmployerProfile.user_id == user.id))

    if profile is None:
        profile = EmployerProfile(
            user_id=user.id,
            company_name=f"Doanh nghiệp mẫu – {DOMAIN_NAMES[domain]}",
            description="Tài khoản mẫu, tin tuyển dụng lấy từ bộ dữ liệu VietJobs.",
        )
        database_session.add(profile)
        database_session.flush()

    return profile


def build_job(profile: EmployerProfile, row: dict[str, str]) -> Job | None:
    title = (row.get("job_title") or "").strip()[:MAX_TITLE_LENGTH]
    description = (row.get("description") or "").strip()[:MAX_TEXT_LENGTH]
    requirements = (row.get("requirements_text") or "").strip()[:MAX_TEXT_LENGTH]

    if not title or not description:
        return None

    return Job(
        employer_profile_id=profile.id,
        title=title,
        description=description,
        requirements=requirements or "Không nêu yêu cầu cụ thể.",
        location=map_location(row.get("location")),
        employment_type=map_employment_type(row.get("contract_type")),
    )


# Thêm tin vào database, bỏ qua tin đã có (cùng doanh nghiệp, tiêu đề, mô tả).
# Trả về (số tin thêm mới, số tin bỏ qua).
def seed(
    database_session,
    picked: list[tuple[str, dict[str, str]]],
    password: str,
) -> tuple[int, int]:
    password_hash = hash_password(password)
    added = skipped = 0

    for domain, row in picked:
        profile = get_or_create_employer(database_session, domain, password_hash)
        job = build_job(profile, row)

        if job is None:
            skipped += 1
            continue

        exists = database_session.scalar(
            select(Job.id).where(
                Job.employer_profile_id == profile.id,
                Job.title == job.title,
                Job.description == job.description,
            )
        )

        if exists:
            skipped += 1
            continue

        database_session.add(job)
        added += 1

    database_session.commit()

    return added, skipped


# Xóa toàn bộ tài khoản mẫu và dữ liệu gắn với tin của chúng.
def remove(database_session) -> int:
    users = list(database_session.scalars(select(User).where(User.email.like(f"{EMAIL_PREFIX}%{EMAIL_DOMAIN}"))))
    user_ids = [user.id for user in users]

    if not user_ids:
        return 0

    profile_ids = list(database_session.scalars(
        select(EmployerProfile.id).where(EmployerProfile.user_id.in_(user_ids))
    ))
    job_ids = list(database_session.scalars(select(Job.id).where(Job.employer_profile_id.in_(profile_ids))))

    for model in (JobMatch, JobClassification, JobEmbedding, JobSkillSet, JobApplication):
        database_session.execute(delete(model).where(model.job_id.in_(job_ids)))

    database_session.execute(delete(Job).where(Job.id.in_(job_ids)))
    database_session.execute(delete(EmployerProfile).where(EmployerProfile.id.in_(profile_ids)))
    database_session.execute(delete(User).where(User.id.in_(user_ids)))
    database_session.commit()

    return len(job_ids)


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Nạp tin tuyển dụng mẫu từ VietJobs.")
    parser.add_argument("--file", type=Path, default=None, help="Đường dẫn file CSV của VietJobs.")
    parser.add_argument("--per-domain", type=int, default=DEFAULT_JOBS_PER_DOMAIN, help="Số tin mỗi nhóm nghề.")
    parser.add_argument("--password", default=DEFAULT_PASSWORD, help="Mật khẩu của các tài khoản mẫu.")
    parser.add_argument("--remove", action="store_true", help="Xóa toàn bộ tài khoản và tin mẫu.")

    return parser.parse_args(argv)


def main(argv: list[str] | None = None, session_factory=SessionLocal) -> int:
    args = parse_args(argv)
    create_database_tables()
    database_session = session_factory()

    try:
        if args.remove:
            count = remove(database_session)
            print(f"Đã xóa {count} tin mẫu và các tài khoản mẫu.")
            return 0

        path = find_vietjobs_file(args.file or VIETJOBS_DIR)

        if path is None:
            print(f"Chưa có file CSV của VietJobs trong {VIETJOBS_DIR}. Xem backend/data/README.md.")
            return 1

        picked = pick_rows(read_vietjobs_with_extra_columns(path), args.per_domain)
        added, skipped = seed(database_session, picked, args.password)
    finally:
        database_session.close()

    print(f"Đã thêm {added} tin, bỏ qua {skipped} tin đã có hoặc thiếu nội dung.")
    print(f"Tài khoản mẫu: {EMAIL_PREFIX}<nhóm nghề>{EMAIL_DOMAIN}, mật khẩu: {args.password}")
    print("Ví dụ: " + ", ".join(employer_email(code) for code, *_ in VIETJOBS_DOMAINS[:2]))

    return 0


# Đọc VietJobs kèm hai cột location và contract_type (nếu có) để điền địa điểm,
# loại hình. Thiếu hai cột này vẫn chạy, chỉ là để trống.
def read_vietjobs_with_extra_columns(path: Path) -> list[dict[str, str]]:
    import csv

    base_rows = read_vietjobs(path)
    dataset.allow_large_csv_fields()

    with path.open(encoding="utf-8-sig", newline="") as file:
        extra = [
            {"location": row.get("location") or "", "contract_type": row.get("contract_type") or ""}
            for row in csv.DictReader(file)
        ]

    return [{**row, **more} for row, more in zip(base_rows, extra)]


if __name__ == "__main__":
    sys.exit(main())
