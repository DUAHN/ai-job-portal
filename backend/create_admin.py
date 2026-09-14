"""Tạo hoặc cập nhật một tài khoản quản trị viên.

Đăng ký công khai chỉ cho phép candidate và employer, nên tài khoản admin
phải được tạo bằng script này.

Cách dùng, chạy từ thư mục backend:

    .venv\\Scripts\\python.exe create_admin.py

Script sẽ hỏi email và mật khẩu. Nếu email đã tồn tại thì tài khoản đó
được nâng lên quyền admin và đặt lại mật khẩu.
"""

import getpass
import sys

from sqlalchemy import select

from app.database import SessionLocal, create_database_tables
from app.models import User, UserRole
from app.security import hash_password


MINIMUM_PASSWORD_LENGTH = 8


def main() -> int:
    create_database_tables()

    email = input("Email quản trị viên: ").strip().lower()

    if not email or "@" not in email:
        print("Email không hợp lệ.")
        return 1

    password = getpass.getpass("Mật khẩu: ")

    if len(password) < MINIMUM_PASSWORD_LENGTH:
        print(
            f"Mật khẩu phải có ít nhất {MINIMUM_PASSWORD_LENGTH} ký tự."
        )
        return 1

    if password != getpass.getpass("Nhập lại mật khẩu: "):
        print("Hai lần nhập mật khẩu không khớp.")
        return 1

    database_session = SessionLocal()

    try:
        user = database_session.scalar(
            select(User).where(User.email == email)
        )

        if user:
            user.role = UserRole.ADMIN.value
            user.hashed_password = hash_password(password)
            user.is_active = True
            action = "Đã cập nhật"
        else:
            user = User(
                email=email,
                hashed_password=hash_password(password),
                role=UserRole.ADMIN.value,
            )
            database_session.add(user)
            action = "Đã tạo"

        database_session.commit()
        database_session.refresh(user)

        print(f"{action} tài khoản quản trị viên: {user.email}")
        return 0
    finally:
        database_session.close()


if __name__ == "__main__":
    sys.exit(main())
