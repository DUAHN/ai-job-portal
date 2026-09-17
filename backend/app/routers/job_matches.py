from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import candidate_required
from app.matching import match_cv_with_job
from app.models import (
    CV,
    CVExtraction,
    CandidateProfile,
    EmployerProfile,
    Job,
    JobMatch,
    User,
)
from app.schemas import JobMatchResponse


router = APIRouter(
    prefix="/candidate",
    tags=["Job Matching"],
)


# Ứng viên phải có hồ sơ trước khi xem điểm phù hợp.
def get_candidate_profile(
    current_user: User,
    database_session: Session,
) -> CandidateProfile:
    profile = database_session.scalar(
        select(CandidateProfile).where(
            CandidateProfile.user_id == current_user.id
        )
    )

    if not profile:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cần tạo hồ sơ ứng viên trước khi xem điểm phù hợp",
        )

    return profile


# Mỗi ứng viên chỉ giữ một CV nên luôn lấy CV của hồ sơ đang đăng nhập.
# Đây cũng là chỗ bảo đảm ứng viên không xem được kết quả của CV người khác.
def get_current_cv(
    profile: CandidateProfile,
    database_session: Session,
) -> CV:
    cv = database_session.scalar(
        select(CV).where(CV.candidate_profile_id == profile.id)
    )

    if not cv:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chưa có CV nào được tải lên",
        )

    return cv


# Chỉ chấm điểm với tin đang tuyển của nhà tuyển dụng còn hoạt động,
# giống hệt điều kiện của phần việc làm công khai và phần ứng tuyển.
def get_open_job(job_id: int, database_session: Session) -> Job:
    job = database_session.scalar(
        select(Job)
        .join(
            EmployerProfile,
            Job.employer_profile_id == EmployerProfile.id,
        )
        .join(User, EmployerProfile.user_id == User.id)
        .where(
            Job.id == job_id,
            Job.is_active.is_(True),
            User.is_active.is_(True),
        )
    )

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy công việc đang tuyển",
        )

    return job


# Danh sách kỹ năng đã trích xuất của một CV.
# CV chưa được trích xuất thì trả về danh sách rỗng, khi đó điểm phù hợp
# chỉ dựa vào phần ngữ nghĩa thay vì báo lỗi.
def get_cv_skills(cv: CV, database_session: Session) -> list[str]:
    extraction = database_session.scalar(
        select(CVExtraction).where(CVExtraction.cv_id == cv.id)
    )

    if not extraction:
        return []

    return list(extraction.skills or [])


# Tìm kết quả đã lưu của một cặp CV và tin tuyển dụng.
def find_saved_match(
    cv_id: int,
    job_id: int,
    database_session: Session,
) -> JobMatch | None:
    return database_session.scalar(
        select(JobMatch).where(
            JobMatch.cv_id == cv_id,
            JobMatch.job_id == job_id,
        )
    )


# Chấm điểm một cặp CV và tin rồi lưu vào bảng job_matches.
# Mỗi cặp chỉ giữ một kết quả mới nhất nên bản cũ được ghi đè.
def run_match(
    cv: CV,
    cv_skills: list[str],
    job: Job,
    database_session: Session,
) -> JobMatch:
    result = match_cv_with_job(
        cv.extracted_text,
        cv_skills,
        job.title,
        job.description,
        job.requirements,
    )

    match = find_saved_match(cv.id, job.id, database_session)

    if match is None:
        match = JobMatch(cv_id=cv.id, job_id=job.id)
        database_session.add(match)

    match.semantic_score = result["semantic_score"]
    match.skill_score = result["skill_score"]
    match.overall_score = result["overall_score"]
    match.matched_skills = result["matched_skills"]
    match.missing_skills = result["missing_skills"]
    match.model_name = result["model_name"]
    match.created_at = datetime.now(timezone.utc)

    return match


# Xem điểm phù hợp giữa CV của mình và một tin tuyển dụng.
# Đã chấm rồi thì trả về kết quả đã lưu, chưa có thì chấm và lưu lại.
@router.get(
    "/jobs/{job_id}/match",
    response_model=JobMatchResponse,
)
def read_job_match(
    job_id: int,
    current_user: Annotated[User, Depends(candidate_required)],
    database_session: Annotated[Session, Depends(get_db)],
) -> JobMatch:
    profile = get_candidate_profile(current_user, database_session)
    cv = get_current_cv(profile, database_session)
    job = get_open_job(job_id, database_session)

    saved_match = find_saved_match(cv.id, job.id, database_session)

    if saved_match:
        return saved_match

    match = run_match(
        cv,
        get_cv_skills(cv, database_session),
        job,
        database_session,
    )

    database_session.commit()
    database_session.refresh(match)

    return match


# Chấm lại điểm phù hợp cho một cặp CV và tin, kết quả mới đè kết quả cũ.
# Dùng khi tin tuyển dụng được sửa nội dung hoặc khi đổi cách tính.
@router.post(
    "/jobs/{job_id}/match",
    response_model=JobMatchResponse,
)
def rerun_job_match(
    job_id: int,
    current_user: Annotated[User, Depends(candidate_required)],
    database_session: Annotated[Session, Depends(get_db)],
) -> JobMatch:
    profile = get_candidate_profile(current_user, database_session)
    cv = get_current_cv(profile, database_session)
    job = get_open_job(job_id, database_session)

    match = run_match(
        cv,
        get_cv_skills(cv, database_session),
        job,
        database_session,
    )

    database_session.commit()
    database_session.refresh(match)

    return match
