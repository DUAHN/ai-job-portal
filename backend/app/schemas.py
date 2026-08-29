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

# Dữ liệu ứng viên dùng để tạo hoặc cập nhật hồ sơ.
class CandidateProfileUpdate(BaseModel):
    full_name: str = Field(min_length=1, max_length=150)
    phone: str | None = Field(default=None, max_length=20)
    location: str | None = Field(default=None, max_length=150)
    bio: str | None = Field(default=None, max_length=2000)


# Hồ sơ ứng viên được trả về cho frontend.
class CandidateProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    full_name: str
    phone: str | None
    location: str | None
    bio: str | None