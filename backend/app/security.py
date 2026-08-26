from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

from app.config import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    ALGORITHM,
    SECRET_KEY,
)


# Sử dụng thuật toán băm mật khẩu an toàn được pwdlib khuyến nghị.
password_hash = PasswordHash.recommended()


# Chuyển mật khẩu thật thành chuỗi đã băm trước khi lưu database.
def hash_password(password: str) -> str:
    return password_hash.hash(password)


# Kiểm tra mật khẩu người dùng nhập với chuỗi đã lưu.
def verify_password(password: str, hashed_password: str) -> bool:
    return password_hash.verify(password, hashed_password)


# Tạo token đăng nhập có thời hạn.
def create_access_token(subject: str) -> str:
    expires_at = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload = {
        "sub": subject,
        "exp": expires_at,
    }

    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM,
    )


# Kiểm tra chữ ký và đọc nội dung token.
def decode_access_token(token: str) -> dict:
    return jwt.decode(
        token,
        SECRET_KEY,
        algorithms=[ALGORITHM],
    )