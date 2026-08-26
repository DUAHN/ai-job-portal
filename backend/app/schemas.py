from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# Dữ liệu người dùng gửi khi đăng ký.
class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    # Admin không được tự đăng ký từ API công khai.
    role: Literal["candidate", "employer"]


# Dữ liệu người dùng gửi khi đăng nhập.
class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


# Token được trả về sau khi đăng nhập thành công.
class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# Thông tin tài khoản an toàn được trả về cho frontend.
class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    role: str
    is_active: bool