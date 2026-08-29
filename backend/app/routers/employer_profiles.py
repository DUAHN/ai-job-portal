from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import employer_required
from app.models import EmployerProfile, User
from app.schemas import (
    EmployerProfileResponse,
    EmployerProfileUpdate,
)


router = APIRouter(
    prefix="/employer",
    tags=["Employer Profiles"],
)


# Trả về hồ sơ của nhà tuyển dụng đang đăng nhập.
@router.get(
    "/profile",
    response_model=EmployerProfileResponse,
)
def read_employer_profile(
    current_user: Annotated[User, Depends(employer_required)],
    database_session: Annotated[Session, Depends(get_db)],
) -> EmployerProfile:
    profile = database_session.scalar(
        select(EmployerProfile).where(
            EmployerProfile.user_id == current_user.id
        )
    )

    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chưa có hồ sơ nhà tuyển dụng",
        )

    return profile


# Tạo mới hoặc cập nhật hồ sơ của nhà tuyển dụng đang đăng nhập.
@router.put(
    "/profile",
    response_model=EmployerProfileResponse,
)
def update_employer_profile(
    profile_data: EmployerProfileUpdate,
    current_user: Annotated[User, Depends(employer_required)],
    database_session: Annotated[Session, Depends(get_db)],
) -> EmployerProfile:
    profile = database_session.scalar(
        select(EmployerProfile).where(
            EmployerProfile.user_id == current_user.id
        )
    )

    if not profile:
        profile = EmployerProfile(
            user_id=current_user.id,
            **profile_data.model_dump(),
        )
        database_session.add(profile)
    else:
        for field_name, field_value in profile_data.model_dump().items():
            setattr(profile, field_name, field_value)

    database_session.commit()
    database_session.refresh(profile)

    return profile