import math
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.job_options import EMPLOYMENT_TYPES, JOB_LOCATIONS
from app.models import EmployerProfile, Job, User
from app.schemas import (
    JobFilterOptionsResponse,
    PublicJobPageResponse,
    PublicJobResponse,
)


router = APIRouter(
    prefix="/jobs",
    tags=["Public Jobs"],
)

# Giới hạn số việc làm trả về trong một trang.
DEFAULT_PAGE_SIZE = 10
MAX_PAGE_SIZE = 50


# Tin của nhà tuyển dụng đang bị khóa tài khoản phải biến mất khỏi phần
# công khai cho tới khi quản trị viên mở khóa lại.
def join_active_employer(query):
    return query.join(
        EmployerProfile,
        Job.employer_profile_id == EmployerProfile.id,
    ).join(
        User,
        EmployerProfile.user_id == User.id,
    ).where(User.is_active.is_(True))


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


# Trả về các giá trị địa điểm và loại hình đang có để hiển thị trong bộ lọc.
@router.get(
    "/filters",
    response_model=JobFilterOptionsResponse,
)
def read_job_filter_options(
    database_session: Annotated[Session, Depends(get_db)],
) -> JobFilterOptionsResponse:
    used_locations = set(
        database_session.scalars(
            join_active_employer(select(Job.location))
            .where(
                Job.is_active.is_(True),
                Job.location.is_not(None),
                Job.location != "",
            )
            .distinct()
        ).all()
    )

    used_employment_types = set(
        database_session.scalars(
            join_active_employer(select(Job.employment_type))
            .where(
                Job.is_active.is_(True),
                Job.employment_type.is_not(None),
                Job.employment_type != "",
            )
            .distinct()
        ).all()
    )

    # Sắp xếp theo thứ tự trong danh sách chuẩn thay vì theo bảng chữ cái,
    # vì SQLite sắp xếp tiếng Việt có dấu không đúng thứ tự mong đợi.
    return JobFilterOptionsResponse(
        locations=[
            location
            for location in JOB_LOCATIONS
            if location in used_locations
        ],
        employment_types=[
            employment_type
            for employment_type in EMPLOYMENT_TYPES
            if employment_type in used_employment_types
        ],
    )


# Trả về một trang các công việc đang hoạt động theo từ khóa và bộ lọc.
@router.get(
    "",
    response_model=PublicJobPageResponse,
)
def list_public_jobs(
    database_session: Annotated[Session, Depends(get_db)],
    # Từ khóa tìm trong tiêu đề, mô tả, yêu cầu và tên doanh nghiệp.
    q: Annotated[str | None, Query(max_length=200)] = None,
    location: Annotated[str | None, Query(max_length=150)] = None,
    employment_type: Annotated[str | None, Query(max_length=50)] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[
        int,
        Query(ge=1, le=MAX_PAGE_SIZE),
    ] = DEFAULT_PAGE_SIZE,
) -> PublicJobPageResponse:
    filters = [Job.is_active.is_(True)]

    keyword = (q or "").strip()

    if keyword:
        pattern = f"%{keyword}%"
        filters.append(
            or_(
                Job.title.ilike(pattern),
                Job.description.ilike(pattern),
                Job.requirements.ilike(pattern),
                EmployerProfile.company_name.ilike(pattern),
            )
        )

    if location and location.strip():
        filters.append(Job.location == location.strip())

    if employment_type and employment_type.strip():
        filters.append(Job.employment_type == employment_type.strip())

    base_join = join_active_employer(select(Job))

    total = database_session.scalar(
        join_active_employer(select(func.count()).select_from(Job))
        .where(*filters)
    )
    total = total or 0

    rows = database_session.execute(
        base_join.add_columns(EmployerProfile.company_name)
        .where(*filters)
        .order_by(Job.created_at.desc(), Job.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return PublicJobPageResponse(
        items=[
            create_public_job_response(job, company_name)
            for job, company_name in rows
        ],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=max(1, math.ceil(total / page_size)),
    )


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
        join_active_employer(select(Job, EmployerProfile.company_name))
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
