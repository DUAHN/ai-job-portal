from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import EmployerProfile, Job
from app.schemas import PublicJobResponse


router = APIRouter(
    prefix="/jobs",
    tags=["Public Jobs"],
)


# Chuyển dữ liệu database thành dữ liệu công khai.
def create_public_job_response(
    job: Job,
    company_name: str,
) -> PublicJobResponse:
    return PublicJobResponse(
        id=job.id,
        title=job.title,
        description=job.description,
        requirements=job.requirements,
        location=job.location,
        employment_type=job.employment_type,
        company_name=company_name,
        created_at=job.created_at,
    )


# Trả về danh sách các công việc đang hoạt động.
@router.get(
    "",
    response_model=list[PublicJobResponse],
)
def list_public_jobs(
    database_session: Annotated[Session, Depends(get_db)],
) -> list[PublicJobResponse]:
    rows = database_session.execute(
        select(Job, EmployerProfile.company_name)
        .join(
            EmployerProfile,
            Job.employer_profile_id == EmployerProfile.id,
        )
        .where(Job.is_active.is_(True))
        .order_by(Job.created_at.desc())
    ).all()

    return [
        create_public_job_response(job, company_name)
        for job, company_name in rows
    ]


# Trả về chi tiết một công việc đang hoạt động.
@router.get(
    "/{job_id}",
    response_model=PublicJobResponse,
)
def read_public_job(
    job_id: int,
    database_session: Annotated[Session, Depends(get_db)],
) -> PublicJobResponse:
    row = database_session.execute(
        select(Job, EmployerProfile.company_name)
        .join(
            EmployerProfile,
            Job.employer_profile_id == EmployerProfile.id,
        )
        .where(
            Job.id == job_id,
            Job.is_active.is_(True),
        )
    ).first()

    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy công việc",
        )

    job, company_name = row

    return create_public_job_response(job, company_name)