from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import industry_filter, job_embeddings, job_skill_cache
from app.database import get_db
from app.dependencies import employer_required
from app.models import EmployerProfile, Job, User
from app.schemas import JobCreate, JobResponse, JobUpdate


router = APIRouter(
    prefix="/employer/jobs",
    tags=["Employer Jobs"],
)


# Tìm hồ sơ doanh nghiệp của tài khoản đang đăng nhập.
def get_employer_profile(
    current_user: User,
    database_session: Session,
) -> EmployerProfile:
    profile = database_session.scalar(
        select(EmployerProfile).where(
            EmployerProfile.user_id == current_user.id
        )
    )

    if not profile:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cần tạo hồ sơ nhà tuyển dụng trước",
        )

    return profile


# Tạo một công việc thuộc doanh nghiệp đang đăng nhập.
@router.post(
    "",
    response_model=JobResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_job(
    job_data: JobCreate,
    current_user: Annotated[User, Depends(employer_required)],
    database_session: Annotated[Session, Depends(get_db)],
) -> Job:
    profile = get_employer_profile(current_user, database_session)

    job = Job(
        employer_profile_id=profile.id,
        **job_data.model_dump(),
    )

    database_session.add(job)
    database_session.commit()
    database_session.refresh(job)

    return job


# Trả về các công việc thuộc doanh nghiệp đang đăng nhập.
@router.get(
    "",
    response_model=list[JobResponse],
)
def list_employer_jobs(
    current_user: Annotated[User, Depends(employer_required)],
    database_session: Annotated[Session, Depends(get_db)],
) -> list[Job]:
    profile = get_employer_profile(current_user, database_session)

    jobs = database_session.scalars(
        select(Job)
        .where(Job.employer_profile_id == profile.id)
        .order_by(Job.created_at.desc())
    ).all()

    return list(jobs)


# Trả về một công việc thuộc doanh nghiệp đang đăng nhập.
@router.get(
    "/{job_id}",
    response_model=JobResponse,
)
def read_employer_job(
    job_id: int,
    current_user: Annotated[User, Depends(employer_required)],
    database_session: Annotated[Session, Depends(get_db)],
) -> Job:
    profile = get_employer_profile(current_user, database_session)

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


# Cập nhật một công việc thuộc doanh nghiệp đang đăng nhập.
@router.put(
    "/{job_id}",
    response_model=JobResponse,
)
def update_employer_job(
    job_id: int,
    job_data: JobUpdate,
    current_user: Annotated[User, Depends(employer_required)],
    database_session: Annotated[Session, Depends(get_db)],
) -> Job:
    profile = get_employer_profile(current_user, database_session)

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

    for field_name, field_value in job_data.model_dump().items():
        setattr(job, field_name, field_value)

    # Nội dung tin đổi thì nhóm ngành và vector đã lưu có thể không còn đúng.
    industry_filter.delete_job_classification(job.id, database_session)
    job_embeddings.delete_job_embedding(job.id, database_session)
    job_skill_cache.delete_job_skills(job.id, database_session)

    database_session.commit()
    database_session.refresh(job)

    return job