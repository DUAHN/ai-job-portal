import re
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.job_options import EMPLOYMENT_TYPES, JOB_LOCATIONS


# Số điện thoại Việt Nam, chấp nhận cả dạng +84 và các dấu phân cách.
PHONE_PATTERN = re.compile(r"^[0-9+\-\s().]{8,20}$")

# Website phải có giao thức để frontend mở được bằng thẻ liên kết.
WEBSITE_PATTERN = re.compile(r"^https?://\S+$", re.IGNORECASE)


# Bỏ khoảng trắng thừa và từ chối chuỗi chỉ toàn khoảng trắng.
def clean_required_text(value: str, field_label: str) -> str:
    cleaned = value.strip()

    if not cleaned:
        raise ValueError(f"{field_label} không được để trống")

    return cleaned


# Trường không bắt buộc: chuỗi rỗng được coi như không nhập.
def clean_optional_text(value: str | None) -> str | None:
    if value is None:
        return None

    cleaned = value.strip()

    return cleaned or None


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

# Một tài khoản trong danh sách quản trị.
class AdminUserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    role: str
    is_active: bool
    created_at: datetime


# Một công việc trong danh sách quản trị, gồm cả tin đã tạm dừng.
class AdminJobResponse(BaseModel):
    id: int
    title: str
    company_name: str
    location: str | None
    employment_type: str | None
    is_active: bool
    application_count: int
    created_at: datetime


# Dữ liệu quản trị viên gửi khi khóa hoặc mở tài khoản, ẩn hoặc hiện tin.
class ActiveStatusUpdate(BaseModel):
    is_active: bool


# Số liệu tổng quan hiển thị trên trang quản trị.
class AdminOverviewResponse(BaseModel):
    candidate_count: int
    employer_count: int
    admin_count: int
    locked_user_count: int
    active_job_count: int
    paused_job_count: int
    application_count: int

# Dữ liệu ứng viên dùng để tạo hoặc cập nhật hồ sơ.
class CandidateProfileUpdate(BaseModel):
    full_name: str = Field(min_length=1, max_length=150)
    phone: str | None = Field(default=None, max_length=20)
    location: str | None = Field(default=None, max_length=150)
    bio: str | None = Field(default=None, max_length=2000)

    @field_validator("full_name")
    @classmethod
    def check_full_name(cls, value: str) -> str:
        return clean_required_text(value, "Họ và tên")

    @field_validator("phone")
    @classmethod
    def check_phone(cls, value: str | None) -> str | None:
        cleaned = clean_optional_text(value)

        if cleaned and not PHONE_PATTERN.match(cleaned):
            raise ValueError(
                "Số điện thoại chỉ gồm chữ số và có từ 8 đến 20 ký tự"
            )

        return cleaned

    @field_validator("location", "bio")
    @classmethod
    def trim_optional_fields(cls, value: str | None) -> str | None:
        return clean_optional_text(value)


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

    @field_validator("company_name")
    @classmethod
    def check_company_name(cls, value: str) -> str:
        return clean_required_text(value, "Tên doanh nghiệp")

    @field_validator("website")
    @classmethod
    def check_website(cls, value: str | None) -> str | None:
        cleaned = clean_optional_text(value)

        if cleaned and not WEBSITE_PATTERN.match(cleaned):
            raise ValueError(
                "Website phải bắt đầu bằng http:// hoặc https://"
            )

        return cleaned

    @field_validator("location", "description")
    @classmethod
    def trim_optional_fields(cls, value: str | None) -> str | None:
        return clean_optional_text(value)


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

    @field_validator("title")
    @classmethod
    def check_title(cls, value: str) -> str:
        return clean_required_text(value, "Tiêu đề")

    @field_validator("description")
    @classmethod
    def check_description(cls, value: str) -> str:
        return clean_required_text(value, "Mô tả công việc")

    @field_validator("requirements")
    @classmethod
    def check_requirements(cls, value: str) -> str:
        return clean_required_text(value, "Yêu cầu ứng viên")

    # Chỉ chấp nhận các giá trị có trong dropdown, tránh dữ liệu tự do
    # làm hỏng bộ lọc việc làm.
    @field_validator("location")
    @classmethod
    def check_location(cls, value: str | None) -> str | None:
        if not value:
            return None

        if value not in JOB_LOCATIONS:
            raise ValueError(
                "Địa điểm không hợp lệ, vui lòng chọn trong danh sách"
            )

        return value

    @field_validator("employment_type")
    @classmethod
    def check_employment_type(cls, value: str | None) -> str | None:
        if not value:
            return None

        if value not in EMPLOYMENT_TYPES:
            raise ValueError(
                "Loại hình không hợp lệ, vui lòng chọn trong danh sách"
            )

        return value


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


# Một trang kết quả tìm kiếm việc làm công khai.
class PublicJobPageResponse(BaseModel):
    items: list[PublicJobResponse]

    # Tổng số công việc khớp bộ lọc, không phải số công việc trong trang này.
    total: int
    page: int
    page_size: int
    total_pages: int


# Các giá trị có sẵn để người dùng chọn khi lọc việc làm.
class JobFilterOptionsResponse(BaseModel):
    locations: list[str]
    employment_types: list[str]


# Các giá trị nhà tuyển dụng được chọn khi đăng hoặc sửa tin.
class JobOptionsResponse(BaseModel):
    locations: list[str]
    employment_types: list[str]

# Trạng thái đơn ứng tuyển mà nhà tuyển dụng được phép đặt.
ApplicationStatusValue = Literal[
    "submitted",
    "reviewing",
    "accepted",
    "rejected",
]


# Dữ liệu nhà tuyển dụng gửi khi đổi trạng thái một đơn ứng tuyển.
class ApplicationStatusUpdate(BaseModel):
    status: ApplicationStatusValue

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

    # available: tin còn nhận hồ sơ.
    # paused: nhà tuyển dụng đã tạm dừng tin.
    # unavailable: tài khoản nhà tuyển dụng đang bị khóa.
    job_availability: Literal["available", "paused", "unavailable"]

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



# Thông tin CV của ứng viên, không kèm nội dung văn bản.
class CVResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    candidate_profile_id: int
    original_filename: str

    # completed: đọc được chữ. completed_ocr: PDF dạng ảnh, chữ đọc bằng OCR.
    # no_text: không lấy được chữ, kể cả bằng OCR.
    processing_status: str

    uploaded_at: datetime


# Thông tin CV kèm nội dung văn bản đã đọc được từ PDF.
class CVDetailResponse(CVResponse):
    extracted_text: str | None


# Kết quả trích xuất thông tin có cấu trúc từ văn bản CV.
class CVExtractionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    cv_id: int

    skills: list[str]

    # Mỗi mục học vấn gồm institution, degree, time_period, details.
    education: list[dict[str, str]]

    # Mỗi mục kinh nghiệm gồm position, company, time_period, details.
    experience: list[dict[str, str]]

    professional_summary: str | None

    # Tên phương pháp trích xuất, dùng để so sánh khi đổi sang LLM.
    model_name: str | None

    extracted_at: datetime


# Một ngành kèm xác suất, dùng trong danh sách các ngành có điểm cao nhất.
class IndustryScoreResponse(BaseModel):
    label: str
    label_name: str
    confidence: float


# Nhóm ngành của CV do mô hình phân loại dự đoán.
class CVClassificationResponse(BaseModel):
    id: int
    cv_id: int

    # Mã ngành và tên tiếng Việt, ví dụ INFORMATION-TECHNOLOGY.
    label: str
    label_name: str

    # Xác suất của ngành được chọn, từ 0 đến 1.
    confidence: float

    # Các ngành có xác suất cao nhất, sắp giảm dần.
    top_labels: list[IndustryScoreResponse]

    # Độ tin cậy có đạt ngưỡng lọc tin theo ngành không (min_confidence lấy
    # từ INDUSTRY_FILTER_MIN_CONFIDENCE). Chưa đạt thì giao diện hiện
    # "Chưa xác định rõ ngành" thay vì nêu ngành đứng đầu như một kết luận.
    is_confident: bool
    min_confidence: float

    model_name: str | None
    classified_at: datetime


# Kết quả đánh giá mức độ phù hợp giữa CV của ứng viên và một tin tuyển dụng.
class JobMatchResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    cv_id: int
    job_id: int

    # Ba điểm số đều nằm trong khoảng từ 0 đến 100.
    semantic_score: float
    skill_score: float
    overall_score: float

    # Kỹ năng tin tuyển dụng yêu cầu mà CV đã thể hiện, và phần còn thiếu.
    matched_skills: list[str]
    missing_skills: list[str]

    # Lời giải thích do LLM sinh ra. None khi chưa sinh hoặc điểm vừa đổi.
    explanation: str | None

    # Tên cách tính đã dùng, ví dụ tên mô hình sinh vector.
    model_name: str | None

    created_at: datetime


# Lời giải thích bằng LLM cho điểm phù hợp giữa CV và một tin tuyển dụng.
class JobMatchExplanationResponse(BaseModel):
    job_id: int

    # ready: đã có lời giải thích.
    # unavailable: chưa cấu hình LLM trong backend/.env.
    # failed: gọi LLM lỗi, có thể thử lại sau.
    status: str

    explanation: str | None

    # Thông báo ngắn cho giao diện khi chưa có lời giải thích.
    message: str | None = None


# Một việc làm được gợi ý cho ứng viên, kèm điểm phù hợp với CV hiện tại.
class JobRecommendationResponse(BaseModel):
    job_id: int
    title: str
    company_name: str
    location: str | None
    employment_type: str | None

    semantic_score: float
    skill_score: float
    overall_score: float

    matched_skills: list[str]
    missing_skills: list[str]

    model_name: str | None
    created_at: datetime


# Một ngành gồm mã và tên tiếng Việt.
class IndustryLabelResponse(BaseModel):
    label: str
    label_name: str


# Thông tin về việc lọc tin tuyển dụng theo nhóm ngành của CV.
class IndustryFilterResponse(BaseModel):
    # True nếu danh sách đề xuất chỉ gồm tin thuộc nhóm ngành phù hợp.
    applied: bool

    # applied, no_classification, low_confidence, model_unavailable,
    # too_few_jobs. Xem app/industry_filter.py.
    reason: str

    # Các ngành cao nhất của CV được dùng để lọc.
    labels: list[IndustryLabelResponse]

    # Số tin đang tuyển được xét và số tin còn lại sau khi lọc.
    total_jobs: int
    kept_jobs: int


# Một trang của danh sách việc làm gợi ý, sắp theo điểm phù hợp giảm dần.
# total là tổng số tin gợi ý (đã chấm, còn đang tuyển, qua bộ lọc ngành).
class JobRecommendationListResponse(BaseModel):
    items: list[JobRecommendationResponse]
    total: int
    page: int = 1
    page_size: int = 10
    total_pages: int = 1
    industry_filter: IndustryFilterResponse | None = None
