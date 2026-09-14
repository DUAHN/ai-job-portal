from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import candidate_required
from app.models import CandidateProfile, User
from app.schemas import (
    CandidateProfileResponse,
    CandidateProfileUpdate,
)


router = APIRouter(
    prefix="/candidate",
    tags=["Candidate Profiles"],
)


# Trả về hồ sơ của ứng viên đang đăng nhập.
@router.get(
    "/profile",
    response_model=CandidateProfileResponse,
)
def read_candidate_profile(
    current_user: Annotated[User, Depends(candidate_required)],
    database_session: Annotated[Session, Depends(get_db)],
) -> CandidateProfile:
    profile = database_session.scalar(
        select(CandidateProfile).where(
            CandidateProfile.user_id == current_user.id
        )
    )

    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chưa có hồ sơ ứng viên",
        )

    return profile


# Tạo mới hoặc cập nhật hồ sơ của ứng viên đang đăng nhập.
@router.put(
    "/profile",
    response_model=CandidateProfileResponse,
)
def update_candidate_profile(
    profile_data: CandidateProfileUpdate,
    current_user: Annotated[User, Depends(candidate_required)],
    database_session: Annotated[Session, Depends(get_db)],
) -> CandidateProfile:
    profile = database_session.scalar(
        select(CandidateProfile).where(
            CandidateProfile.user_id == current_user.id
        )
    )

    if not profile:
        profile = CandidateProfile(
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