from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import admin_required
from app.models import (
    EmployerProfile,
    Job,
    JobApplication,
    User,
    UserRole,
)
from app.schemas import (
    ActiveStatusUpdate,
    AdminJobResponse,
    AdminOverviewResponse,
    AdminUserResponse,
)


router = APIRouter(
    prefix="/admin",
    tags=["Admin"],
)


# Số liệu tổng quan của toàn hệ thống.
@router.get(
    "/overview",
    response_model=AdminOverviewResponse,
)
def read_overview(
    _current_user: Annotated[User, Depends(admin_required)],
    database_session: Annotated[Session, Depends(get_db)],
) -> AdminOverviewResponse:
    def count_users_with_role(role: UserRole) -> int:
        return (
            database_session.scalar(
                select(func.count())
                .select_from(User)
                .where(User.role == role.value)
            )
            or 0
        )

    def count_jobs(is_active: bool) -> int:
        return (
            database_session.scalar(
                select(func.count())
                .select_from(Job)
                .where(Job.is_active.is_(is_active))
            )
            or 0
        )

    locked_user_count = (
        database_session.scalar(
            select(func.count())
            .select_from(User)
            .where(User.is_active.is_(False))
        )
        or 0
    )

    application_count = (
        database_session.scalar(
            select(func.count()).select_from(JobApplication)
        )
        or 0
    )

    return AdminOverviewResponse(
        candidate_count=count_users_with_role(UserRole.CANDIDATE),
        employer_count=count_users_with_role(UserRole.EMPLOYER),
        admin_count=count_users_with_role(UserRole.ADMIN),
        locked_user_count=locked_user_count,
        active_job_count=count_jobs(True),
        paused_job_count=count_jobs(False),
        application_count=application_count,
    )


# Danh sách toàn bộ tài khoản, có thể lọc theo vai trò.
@router.get(
    "/users",
    response_model=list[AdminUserResponse],
)
def list_users(
    _current_user: Annotated[User, Depends(admin_required)],
    database_session: Annotated[Session, Depends(get_db)],
    role: Annotated[str | None, Query(max_length=20)] = None,
) -> list[User]:
    query = select(User).order_by(User.created_at.desc(), User.id.desc())

    if role:
        query = query.where(User.role == role)

    return list(database_session.scalars(query).all())


# Khóa hoặc mở lại một tài khoản.
@router.put(
    "/users/{user_id}/status",
    response_model=AdminUserResponse,
)
def update_user_status(
    user_id: int,
    status_data: ActiveStatusUpdate,
    current_user: Annotated[User, Depends(admin_required)],
    database_session: Annotated[Session, Depends(get_db)],
) -> User:
    # Không cho quản trị viên tự khóa chính mình, tránh mất quyền truy cập.
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Không thể thay đổi trạng thái tài khoản của chính bạn",
        )

    user = database_session.get(User, user_id)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy tài khoản",
        )

    user.is_active = status_data.is_active

    database_session.commit()
    database_session.refresh(user)

    return user


# Danh sách toàn bộ tin tuyển dụng, gồm cả tin đang tạm dừng.
@router.get(
    "/jobs",
    response_model=list[AdminJobResponse],
)
def list_jobs(
    _current_user: Annotated[User, Depends(admin_required)],
    database_session: Annotated[Session, Depends(get_db)],
) -> list[AdminJobResponse]:
    application_counts = (
        select(
            JobApplication.job_id.label("job_id"),
            func.count().label("application_count"),
        )
        .group_by(JobApplication.job_id)
        .subquery()
    )

    rows = database_session.execute(
        select(
            Job,
            EmployerProfile.company_name,
            func.coalesce(application_counts.c.application_count, 0),
        )
        .join(
            EmployerProfile,
            Job.employer_profile_id == EmployerProfile.id,
        )
        .outerjoin(
            application_counts,
            Job.id == application_counts.c.job_id,
        )
        .order_by(Job.created_at.desc(), Job.id.desc())
    ).all()

    return [
        AdminJobResponse(
            id=job.id,
            title=job.title,
            company_name=company_name,
            location=job.location,
            employment_type=job.employment_type,
            is_active=job.is_active,
            application_count=application_count,
            created_at=job.created_at,
        )
        for job, company_name, application_count in rows
    ]


# Ẩn hoặc hiện lại một tin tuyển dụng bất kỳ.
@router.put(
    "/jobs/{job_id}/status",
    response_model=AdminJobResponse,
)
def update_job_status(
    job_id: int,
    status_data: ActiveStatusUpdate,
    _current_user: Annotated[User, Depends(admin_required)],
    database_session: Annotated[Session, Depends(get_db)],
) -> AdminJobResponse:
    row = database_session.execute(
        select(Job, EmployerProfile.company_name)
        .join(
            EmployerProfile,
            Job.employer_profile_id == EmployerProfile.id,
        )
        .where(Job.id == job_id)
    ).first()

    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy công việc",
        )

    job, company_name = row
    job.is_active = status_data.is_active

    database_session.commit()
    database_session.refresh(job)

    application_count = (
        database_session.scalar(
            select(func.count())
            .select_from(JobApplication)
            .where(JobApplication.job_id == job.id)
        )
        or 0
    )

    return AdminJobResponse(
        id=job.id,
        title=job.title,
        company_name=company_name,
        location=job.location,
        employment_type=job.employment_type,
        is_active=job.is_active,
        application_count=application_count,
        created_at=job.created_at,
    )
