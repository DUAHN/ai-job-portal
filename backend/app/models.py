from datetime import datetime, timezone
from enum import Enum
from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    JSON,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


# Các vai trò tài khoản được phép sử dụng trong hệ thống.
class UserRole(str, Enum):
    CANDIDATE = "candidate"
    EMPLOYER = "employer"
    ADMIN = "admin"


# Các trạng thái của một đơn ứng tuyển, do nhà tuyển dụng cập nhật.
class ApplicationStatus(str, Enum):
    SUBMITTED = "submitted"
    REVIEWING = "reviewing"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


# Thông tin chung dùng để đăng nhập và phân quyền.
class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Email không được trùng giữa các tài khoản.
    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False,
    )

    # Chỉ lưu mật khẩu đã được mã hóa, không lưu mật khẩu thật.
    hashed_password: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    role: Mapped[str] = mapped_column(
        String(20),
        default=UserRole.CANDIDATE.value,
        nullable=False,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


# Hồ sơ riêng dành cho ứng viên.
class CandidateProfile(Base):
    __tablename__ = "candidate_profiles"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Mỗi tài khoản ứng viên chỉ có một hồ sơ.
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        unique=True,
        nullable=False,
    )

    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(20))
    location: Mapped[str | None] = mapped_column(String(150))
    bio: Mapped[str | None] = mapped_column(Text)


# Hồ sơ riêng dành cho nhà tuyển dụng.
class EmployerProfile(Base):
    __tablename__ = "employer_profiles"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Mỗi tài khoản nhà tuyển dụng chỉ đại diện cho một hồ sơ doanh nghiệp.
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        unique=True,
        nullable=False,
    )

    company_name: Mapped[str] = mapped_column(String(200), nullable=False)
    website: Mapped[str | None] = mapped_column(String(255))
    location: Mapped[str | None] = mapped_column(String(150))
    description: Mapped[str | None] = mapped_column(Text)

# Thông tin việc làm do nhà tuyển dụng đăng.
class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Liên kết công việc với hồ sơ nhà tuyển dụng.
    employer_profile_id: Mapped[int] = mapped_column(
        ForeignKey("employer_profiles.id"),
        nullable=False,
    )

    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    requirements: Mapped[str] = mapped_column(Text, nullable=False)
    location: Mapped[str | None] = mapped_column(String(150))
    employment_type: Mapped[str | None] = mapped_column(String(50))

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

# File CV và nội dung văn bản được đọc từ PDF.
class CV(Base):
    __tablename__ = "cvs"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Mỗi CV thuộc về một hồ sơ ứng viên.
    candidate_profile_id: Mapped[int] = mapped_column(
        ForeignKey("candidate_profiles.id"),
        nullable=False,
    )

    original_filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    # Chỉ lưu đường dẫn; file PDF thực tế sẽ nằm trong thư mục uploads.
    file_path: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
    )

    # Văn bản thô được PyMuPDF đọc từ PDF.
    extracted_text: Mapped[str | None] = mapped_column(Text)

    processing_status: Mapped[str] = mapped_column(
        String(30),
        default="pending",
        nullable=False,
    )

    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

# Dữ liệu có cấu trúc được NLP/LLM trích xuất từ CV.
class CVExtraction(Base):
    __tablename__ = "cv_extractions"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Mỗi CV có một kết quả trích xuất mới nhất.
    cv_id: Mapped[int] = mapped_column(
        ForeignKey("cvs.id"),
        unique=True,
        nullable=False,
    )

    skills: Mapped[list[str]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )

    education: Mapped[list[dict[str, str]]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )

    experience: Mapped[list[dict[str, str]]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )

    professional_summary: Mapped[str | None] = mapped_column(Text)
    model_name: Mapped[str | None] = mapped_column(String(150))

    extracted_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

# Nhóm ngành của CV do mô hình phân loại tự huấn luyện dự đoán.
class CVClassification(Base):
    __tablename__ = "cv_classifications"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Mỗi CV giữ một kết quả phân loại mới nhất.
    cv_id: Mapped[int] = mapped_column(
        ForeignKey("cvs.id"),
        unique=True,
        nullable=False,
    )

    # Mã ngành, ví dụ INFORMATION-TECHNOLOGY, xem app/industry_labels.py.
    label: Mapped[str] = mapped_column(String(50), nullable=False)

    # Xác suất của ngành được chọn, từ 0 đến 1.
    confidence: Mapped[float] = mapped_column(Float, nullable=False)

    # Các ngành có xác suất cao nhất, mỗi mục gồm label và confidence.
    top_labels: Mapped[list[dict[str, object]]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )

    model_name: Mapped[str | None] = mapped_column(String(150))

    classified_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

# Nhóm ngành của tin tuyển dụng, dự đoán bằng cùng mô hình với CV.
# Dùng để lọc trước tin tuyển dụng khi đề xuất việc làm.
class JobClassification(Base):
    __tablename__ = "job_classifications"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Mỗi tin giữ một kết quả phân loại mới nhất.
    job_id: Mapped[int] = mapped_column(
        ForeignKey("jobs.id"),
        unique=True,
        nullable=False,
    )

    label: Mapped[str] = mapped_column(String(50), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)

    top_labels: Mapped[list[dict[str, object]]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )

    model_name: Mapped[str | None] = mapped_column(String(150))

    classified_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

# Vector ngữ nghĩa của tin tuyển dụng, sinh một lần rồi dùng lại mỗi khi
# chấm điểm. Nhờ vậy khi tải CV lên chỉ cần sinh vector cho CV.
class JobEmbedding(Base):
    __tablename__ = "job_embeddings"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Mỗi tin giữ một vector mới nhất.
    job_id: Mapped[int] = mapped_column(
        ForeignKey("jobs.id"),
        unique=True,
        nullable=False,
    )

    # Các số thực 32 bit ghi liền nhau (app/job_embeddings.py).
    vector: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)

    # Mô hình và cách chia đoạn đã dùng. Khác cấu hình hiện tại thì tính lại.
    model_name: Mapped[str] = mapped_column(String(200), nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


# Kỹ năng mà tin tuyển dụng yêu cầu, đọc một lần từ văn bản của tin rồi dùng
# lại mỗi khi chấm điểm (app/job_skill_cache.py).
class JobSkillSet(Base):
    __tablename__ = "job_skill_sets"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Mỗi tin giữ một danh sách mới nhất.
    job_id: Mapped[int] = mapped_column(
        ForeignKey("jobs.id"),
        unique=True,
        nullable=False,
    )

    skills: Mapped[list[str]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )

    # Phiên bản từ điển kỹ năng đã dùng. Từ điển đổi thì tính lại.
    dictionary_version: Mapped[str] = mapped_column(String(64), nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


# Kết quả đánh giá mức độ phù hợp giữa một CV và một công việc.
class JobMatch(Base):
    __tablename__ = "job_matches"
    __table_args__ = (
        UniqueConstraint(
            "cv_id",
            "job_id",
            name="uq_job_matches_cv_job",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    cv_id: Mapped[int] = mapped_column(
        ForeignKey("cvs.id"),
        nullable=False,
    )

    job_id: Mapped[int] = mapped_column(
        ForeignKey("jobs.id"),
        nullable=False,
    )

    # Các điểm số nằm trong khoảng từ 0 đến 100.
    semantic_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )
    skill_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )
    overall_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    matched_skills: Mapped[list[str]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )
    missing_skills: Mapped[list[str]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )

    explanation: Mapped[str | None] = mapped_column(Text)
    model_name: Mapped[str | None] = mapped_column(String(150))

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

# Hồ sơ ứng tuyển của ứng viên vào một công việc.
class JobApplication(Base):
    __tablename__ = "job_applications"
    __table_args__ = (
        UniqueConstraint(
            "candidate_profile_id",
            "job_id",
            name="uq_job_applications_candidate_job",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    candidate_profile_id: Mapped[int] = mapped_column(
        ForeignKey("candidate_profiles.id"),
        nullable=False,
    )

    job_id: Mapped[int] = mapped_column(
        ForeignKey("jobs.id"),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default=ApplicationStatus.SUBMITTED.value,
        nullable=False,
    )

    applied_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

