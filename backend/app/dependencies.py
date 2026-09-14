from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt.exceptions import InvalidTokenError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, UserRole
from app.security import decode_access_token


bearer_scheme = HTTPBearer()


# Đọc token và tìm tài khoản đang đăng nhập.
def get_current_user(
    credentials: Annotated[
        HTTPAuthorizationCredentials,
        Depends(bearer_scheme),
    ],
    database_session: Annotated[Session, Depends(get_db)],
) -> User:
    authentication_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Không thể xác thực tài khoản",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload.get("sub", ""))
    except (InvalidTokenError, TypeError, ValueError):
        raise authentication_error

    user = database_session.get(User, user_id)

    if not user or not user.is_active:
        raise authentication_error

    return user

# Chỉ cho phép người dùng thuộc một trong các vai trò được chỉ định.
def require_roles(*allowed_roles: UserRole):
    allowed_role_values = {role.value for role in allowed_roles}

    def check_user_role(
        current_user: Annotated[User, Depends(get_current_user)],
    ) -> User:
        if current_user.role not in allowed_role_values:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Bạn không có quyền thực hiện thao tác này",
            )

        return current_user

    return check_user_role

candidate_required = require_roles(UserRole.CANDIDATE)
employer_required = require_roles(UserRole.EMPLOYER)
admin_required = require_roles(UserRole.ADMIN)