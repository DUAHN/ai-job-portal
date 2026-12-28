"""Các câu truy vấn tìm bản ghi của tài khoản đang đăng nhập, dùng chung cho router.

Hàm find_* trả về None khi không có. Hàm require_* báo lỗi HTTP thay vì trả
None, để router không phải lặp lại phần kiểm tra.
"""

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import CV, CandidateProfile, EmployerProfile, Job, User


def find_candidate_profile(
    current_user: User,
    database_session: Session,
) -> CandidateProfile | None:
    return database_session.scalar(
        select(CandidateProfile).where(
            CandidateProfile.user_id == current_user.id
        )
    )


def find_employer_profile(
    current_user: User,
    database_session: Session,
) -> EmployerProfile | None:
    return database_session.scalar(
        select(EmployerProfile).where(
            EmployerProfile.user_id == current_user.id
        )
    )


# Mỗi ứng viên chỉ giữ một CV.
def find_cv(profile: CandidateProfile, database_session: Session) -> CV | None:
    return database_session.scalar(
        select(CV).where(CV.candidate_profile_id == profile.id)
    )


# detail là câu báo lỗi, khác nhau theo việc ứng viên đang định làm.
def require_candidate_profile(
    current_user: User,
    database_session: Session,
    detail: str,
) -> CandidateProfile:
    profile = find_candidate_profile(current_user, database_session)

    if not profile:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=detail,
        )

    return profile


def require_employer_profile(
    current_user: User,
    database_session: Session,
) -> EmployerProfile:
    profile = find_employer_profile(current_user, database_session)

    if not profile:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cần tạo hồ sơ nhà tuyển dụng trước",
        )

    return profile


def require_cv(profile: CandidateProfile, database_session: Session) -> CV:
    cv = find_cv(profile, database_session)

    if not cv:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chưa có CV nào được tải lên",
        )

    return cv


# Tin của doanh nghiệp khác cũng trả 404 để không lộ là tin đó có tồn tại.
def require_owned_job(
    job_id: int,
    profile: EmployerProfile,
    database_session: Session,
) -> Job:
    job = database_session.scalar(
        select(Job).where(
            Job.id == job_id,
            Job.employer_profile_id == profile.id,
        )
    )

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy công việc",
        )

    return job
