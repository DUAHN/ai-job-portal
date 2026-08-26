from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas import UserRegister, UserResponse
from app.security import hash_password


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


# Tạo tài khoản ứng viên hoặc nhà tuyển dụng.
@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_user(
    user_data: UserRegister,
    database_session: Annotated[Session, Depends(get_db)],
) -> User:
    normalized_email = str(user_data.email).lower()

    existing_user = database_session.scalar(
        select(User).where(User.email == normalized_email)
    )

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email đã được sử dụng",
        )

    new_user = User(
        email=normalized_email,
        hashed_password=hash_password(user_data.password),
        role=user_data.role,
    )

    database_session.add(new_user)
    database_session.commit()
    database_session.refresh(new_user)

    return new_user