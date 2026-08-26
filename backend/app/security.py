from pwdlib import PasswordHash


#thuật toán băm mật khẩu an toàn.
password_hash = PasswordHash.recommended()


# Chuyển mật khẩu thật thành chuỗi đã băm trước khi lưu database.
def hash_password(password: str) -> str:
    return password_hash.hash(password)


# Kiểm tra mật khẩu người dùng nhập với chuỗi đã lưu.
def verify_password(password: str, hashed_password: str) -> bool:
    return password_hash.verify(password, hashed_password)