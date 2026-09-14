from datetime import datetime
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

# Dữ liệu dùng để tạo hoặc cập nhật hồ sơ nhà tuyển dụng.
class EmployerProfileUpdate(BaseModel):
    company_name: str = Field(min_length=1, max_length=200)
    website: str | None = Field(default=None, max_length=255)
    location: str | None = Field(default=None, max_length=150)
    description: str | None = Field(default=None, max_length=3000)


# Hồ sơ nhà tuyển dụng được trả về cho frontend.
class EmployerProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    company_name: str
    website: str | None
    location: str | None
    description: str | None

# Dữ liệu dùng để tạo công việc mới.
class JobCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=10000)
    requirements: str = Field(min_length=1, max_length=10000)
    location: str | None = Field(default=None, max_length=150)
    employment_type: str | None = Field(default=None, max_length=50)


# Dữ liệu dùng để cập nhật toàn bộ công việc.
class JobUpdate(JobCreate):
    is_active: bool


# Thông tin công việc được trả về cho frontend.
class JobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employer_profile_id: int
    title: str
    description: str
    requirements: str
    location: str | None
    employment_type: str | None
    is_active: bool
    created_at: datetime

# Thông tin công việc công khai cho ứng viên và khách.
class PublicJobResponse(BaseModel):
    id: int
    title: str
    description: str
    requirements: str
    location: str | None
    employment_type: str | None
    company_name: str
    created_at: datetime

# Kết quả trả về sau khi ứng viên ứng tuyển.
class JobApplicationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    candidate_profile_id: int
    job_id: int
    status: str
    applied_at: datetime


# Một công việc trong danh sách ứng tuyển của ứng viên.
class CandidateApplicationResponse(BaseModel):
    id: int
    job_id: int
    title: str
    company_name: str
    location: str | None
    employment_type: str | None

    # Cho ứng viên biết tin tuyển dụng còn nhận hồ sơ hay đã tạm dừng.
    job_is_active: bool

    status: str
    applied_at: datetime


# Một ứng viên được hiển thị cho nhà tuyển dụng.
class EmployerApplicationResponse(BaseModel):
    id: int
    candidate_profile_id: int
    full_name: str
    email: EmailStr
    location: str | None
    status: str
    applied_at: datetime

