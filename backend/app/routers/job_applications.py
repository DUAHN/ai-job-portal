from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import candidate_required, employer_required
from app.models import (
    CandidateProfile,
    EmployerProfile,
    Job,
    JobApplication,
    User,
)
from app.schemas import (
    ApplicationStatusUpdate,
    CandidateApplicationResponse,
    EmployerApplicationResponse,
    JobApplicationResponse,
)


router = APIRouter(tags=["Job Applications"])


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
            detail="Cần tạo hồ sơ ứng viên trước khi ứng tuyển",
        )

    return profile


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


@router.post(
    "/candidate/applications/{job_id}",
    response_model=JobApplicationResponse,
    status_code=status.HTTP_201_CREATED,
)
def apply_to_job(
    job_id: int,
    current_user: Annotated[User, Depends(candidate_required)],
    database_session: Annotated[Session, Depends(get_db)],
) -> JobApplication:
    candidate_profile = get_candidate_profile(
        current_user,
        database_session,
    )

    # Tin của nhà tuyển dụng đang bị khóa cũng không nhận hồ sơ, giống hệt
    # cách nó bị ẩn khỏi danh sách việc làm công khai.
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

    existing_application = database_session.scalar(
        select(JobApplication).where(
            JobApplication.candidate_profile_id == candidate_profile.id,
            JobApplication.job_id == job_id,
        )
    )

    if existing_application:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bạn đã ứng tuyển công việc này",
        )

    application = JobApplication(
        candidate_profile_id=candidate_profile.id,
        job_id=job.id,
    )

    database_session.add(application)
    database_session.commit()
    database_session.refresh(application)

    return application

@router.delete(
    "/candidate/applications/{job_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def cancel_application(
    job_id: int,
    current_user: Annotated[User, Depends(candidate_required)],
    database_session: Annotated[Session, Depends(get_db)],
) -> Response:
    candidate_profile = get_candidate_profile(
        current_user,
        database_session,
    )

    application = database_session.scalar(
        select(JobApplication).where(
            JobApplication.candidate_profile_id == candidate_profile.id,
            JobApplication.job_id == job_id,
        )
    )

    if not application:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy đơn ứng tuyển",
        )

    database_session.delete(application)
    database_session.commit()

    return Response(status_code=status.HTTP_204_NO_CONTENT)

@router.get(
    "/candidate/applications",
    response_model=list[CandidateApplicationResponse],
)
def list_candidate_applications(
    current_user: Annotated[User, Depends(candidate_required)],
    database_session: Annotated[Session, Depends(get_db)],
) -> list[CandidateApplicationResponse]:
    candidate_profile = get_candidate_profile(
        current_user,
        database_session,
    )

    # Giữ lại cả đơn của tin đã tạm dừng và tin thuộc nhà tuyển dụng đang bị
    # khóa, để ứng viên không mất lịch sử ứng tuyển và vẫn hủy được đơn.
    rows = database_session.execute(
        select(
            JobApplication,
            Job.title,
            Job.location,
            Job.employment_type,
            Job.is_active,
            User.is_active,
            EmployerProfile.company_name,
        )
        .join(Job, JobApplication.job_id == Job.id)
        .join(
            EmployerProfile,
            Job.employer_profile_id == EmployerProfile.id,
        )
        .join(User, EmployerProfile.user_id == User.id)
        .where(
            JobApplication.candidate_profile_id == candidate_profile.id
        )
        .order_by(JobApplication.applied_at.desc())
    ).all()

    def describe_availability(
        job_is_active: bool,
        employer_is_active: bool,
    ) -> str:
        # Tài khoản bị khóa được ưu tiên báo trước, vì lúc đó ứng viên không
        # liên hệ được với nhà tuyển dụng dù tin có đang mở hay không.
        if not employer_is_active:
            return "unavailable"

        return "available" if job_is_active else "paused"

    return [
        CandidateApplicationResponse(
            id=application.id,
            job_id=application.job_id,
            title=title,
            company_name=company_name,
            location=location,
            employment_type=employment_type,
            job_availability=describe_availability(
                job_is_active,
                employer_is_active,
            ),
            status=application.status,
            applied_at=application.applied_at,
        )
        for (
            application,
            title,
            location,
            employment_type,
            job_is_active,
            employer_is_active,
            company_name,
        ) in rows
    ]


@router.get(
    "/employer/jobs/{job_id}/applications",
    response_model=list[EmployerApplicationResponse],
)
def list_job_applications(
    job_id: int,
    current_user: Annotated[User, Depends(employer_required)],
    database_session: Annotated[Session, Depends(get_db)],
) -> list[EmployerApplicationResponse]:
    employer_profile = get_employer_profile(
        current_user,
        database_session,
    )

    job = database_session.scalar(
        select(Job).where(
            Job.id == job_id,
            Job.employer_profile_id == employer_profile.id,
        )
    )

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy công việc",
        )

    # Ứng viên đang bị khóa tài khoản tạm thời biến mất khỏi danh sách,
    # đơn của họ vẫn còn trong database và hiện lại khi được mở khóa.
    rows = database_session.execute(
        select(
            JobApplication,
            CandidateProfile.full_name,
            CandidateProfile.location,
            User.email,
        )
        .join(
            CandidateProfile,
            JobApplication.candidate_profile_id == CandidateProfile.id,
        )
        .join(User, CandidateProfile.user_id == User.id)
        .where(
            JobApplication.job_id == job.id,
            User.is_active.is_(True),
        )
        .order_by(JobApplication.applied_at.desc())
    ).all()

    return [
        EmployerApplicationResponse(
            id=application.id,
            candidate_profile_id=application.candidate_profile_id,
            full_name=full_name,
            email=email,
            location=location,
            status=application.status,
            applied_at=application.applied_at,
        )
        for application, full_name, location, email in rows
    ]


# Nhà tuyển dụng cập nhật trạng thái một đơn ứng tuyển của doanh nghiệp mình.
@router.put(
    "/employer/applications/{application_id}/status",
    response_model=JobApplicationResponse,
)
def update_application_status(
    application_id: int,
    status_data: ApplicationStatusUpdate,
    current_user: Annotated[User, Depends(employer_required)],
    database_session: Annotated[Session, Depends(get_db)],
) -> JobApplication:
    employer_profile = get_employer_profile(
        current_user,
        database_session,
    )

    # Chỉ tìm trong các đơn thuộc công việc của doanh nghiệp đang đăng nhập,
    # nên đơn của doanh nghiệp khác sẽ trả về 404 thay vì bị sửa nhầm.
    application = database_session.scalar(
        select(JobApplication)
        .join(Job, JobApplication.job_id == Job.id)
        .where(
            JobApplication.id == application_id,
            Job.employer_profile_id == employer_profile.id,
        )
    )

    if not application:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy đơn ứng tuyển",
        )

    application.status = status_data.status

    database_session.commit()
    database_session.refresh(application)

    return application
