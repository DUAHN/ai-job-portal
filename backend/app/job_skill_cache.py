"""Lưu sẵn kỹ năng của tin tuyển dụng trong bảng job_skill_sets.

Đọc kỹ năng của một tin (app/job_skills.py) phải quét văn bản với từng cách
viết trong từ điển kỹ năng nên khá tốn thời gian. Nay kỹ năng của tin được đọc
một lần, lần đầu tin được đem ra chấm, rồi lưu lại; lần sau chỉ cần đọc từ
database.

Kết quả lưu kèm phiên bản từ điển. Từ điển hoặc giới hạn số kỹ năng đổi thì kết
quả cũ bị bỏ qua và được tính lại. Nhà tuyển dụng sửa tin thì kết quả bị xóa.
"""

import hashlib

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.job_skills import MAX_JOB_SKILLS, extract_job_skills
from app.models import Job, JobSkillSet
from app.skill_dictionary import SKILL_ALIASES


# Phiên bản từ điển: đổi tên chuẩn, cách viết khác hoặc giới hạn số kỹ năng thì
# chuỗi này đổi theo.
def _build_dictionary_version() -> str:
    digest = hashlib.sha256()
    digest.update(str(MAX_JOB_SKILLS).encode())

    for name in sorted(SKILL_ALIASES):
        digest.update(f"|{name}={','.join(SKILL_ALIASES[name])}".encode())

    return digest.hexdigest()[:16]


DICTIONARY_VERSION = _build_dictionary_version()


# Xóa kỹ năng đã lưu của một tin, dùng khi nhà tuyển dụng sửa nội dung tin.
def delete_job_skills(job_id: int, database_session: Session) -> None:
    database_session.execute(
        delete(JobSkillSet).where(JobSkillSet.job_id == job_id)
    )
    database_session.flush()


# Kỹ năng của các tin, cùng thứ tự với jobs. Tin chưa có, hoặc có nhưng do từ
# điển cũ đọc, thì được đọc lại và lưu.
def get_skills_for_jobs(
    jobs: list[Job],
    database_session: Session,
) -> list[list[str]]:
    if not jobs:
        return []

    saved: dict[int, JobSkillSet] = {}
    job_ids = [job.id for job in jobs]

    # Đọc theo từng nhóm để câu lệnh SQL không có quá nhiều tham số.
    for start in range(0, len(job_ids), 500):
        part = job_ids[start:start + 500]

        for item in database_session.scalars(
            select(JobSkillSet).where(JobSkillSet.job_id.in_(part))
        ):
            saved[item.job_id] = item

    for job in jobs:
        item = saved.get(job.id)

        if item is not None and item.dictionary_version == DICTIONARY_VERSION:
            continue

        if item is None:
            item = JobSkillSet(job_id=job.id)
            database_session.add(item)
            saved[job.id] = item

        item.skills = extract_job_skills(job.requirements, job.description)
        item.dictionary_version = DICTIONARY_VERSION

    database_session.flush()

    return [list(saved[job.id].skills or []) for job in jobs]
