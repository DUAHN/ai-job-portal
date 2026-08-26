from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import User
from app.schemas import (
    TokenResponse,
    UserLogin,
    UserRegister,
    UserResponse,
)
from app.security import (
    create_access_token,
    hash_password,
    verify_password,
)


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


# Kiểm tra email và mật khẩu, sau đó trả về JWT.
@router.post(
    "/login",
    response_model=TokenResponse,
)
def login(
    login_data: UserLogin,
    database_session: Annotated[Session, Depends(get_db)],
) -> TokenResponse:
    normalized_email = str(login_data.email).lower()

    user = database_session.scalar(
        select(User).where(User.email == normalized_email)
    )

    if not user or not verify_password(
        login_data.password,
        user.hashed_password,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email hoặc mật khẩu không đúng",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tài khoản đã bị khóa",
        )

    access_token = create_access_token(str(user.id))

    return TokenResponse(access_token=access_token)


# Trả về thông tin an toàn của tài khoản đang đăng nhập.
@router.get(
    "/me",
    response_model=UserResponse,
)
def read_current_user(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    return current_user