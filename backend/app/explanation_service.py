"""Sinh lời giải thích cho một kết quả so khớp và lưu vào job_matches.explanation.

Lớp nối giữa database, phần dựng câu lệnh (app/match_explanation.py) và phần
gọi LLM (app/llm_client.py).

Lời giải thích chỉ được sinh khi ứng viên mở một tin, rồi lưu lại để lần sau
đọc ngay, không gọi LLM nữa. Thiếu key hoặc LLM lỗi thì trả trạng thái để
giao diện báo nhẹ, điểm số vẫn hiện bình thường.
"""

import logging
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import classification_service, job_classifier, llm_client, match_explanation
from app.industry_labels import label_display_name
from app.job_domains import domain_display_name
from app.models import (
    CV,
    CandidateProfile,
    CVClassification,
    CVExtraction,
    Job,
    JobClassification,
    JobMatch,
    User,
)


logger = logging.getLogger(__name__)

# Trạng thái trả về cho giao diện.
STATUS_READY = "ready"
STATUS_UNAVAILABLE = "unavailable"
STATUS_FAILED = "failed"

MESSAGE_UNAVAILABLE = "Chức năng giải thích bằng AI chưa được bật."
MESSAGE_FAILED = "Chưa tạo được lời giải thích, vui lòng thử lại sau."


@dataclass
class ExplanationResult:
    status: str
    explanation: str | None
    message: str | None = None


# Họ tên, số điện thoại và email của ứng viên, dùng để xóa khỏi văn bản.
def get_personal_values(cv: CV, database_session: Session) -> list[str]:
    row = database_session.execute(
        select(CandidateProfile, User)
        .join(User, CandidateProfile.user_id == User.id)
        .where(CandidateProfile.id == cv.candidate_profile_id)
    ).first()

    if not row:
        return []

    profile, user = row

    return [
        value
        for value in (profile.full_name, profile.phone, user.email)
        if value
    ]


def get_cv_industry(cv: CV, database_session: Session) -> str | None:
    classification = database_session.scalar(
        select(CVClassification).where(CVClassification.cv_id == cv.id)
    )

    # Độ tin cậy thấp thì không nêu ngành, để LLM không nói CV thuộc một
    # ngành mà mô hình chưa chắc chắn.
    if not classification or not classification_service.is_confident(classification):
        return None

    return label_display_name(classification.label)


def get_job_industry(job: Job, database_session: Session) -> str | None:
    classification = database_session.scalar(
        select(JobClassification).where(JobClassification.job_id == job.id)
    )

    if not classification:
        return None

    # Tin do mô hình nhóm nghề phân loại thì nhãn là mã nhóm nghề VietJobs.
    if job_classifier.is_job_model_name(classification.model_name):
        return domain_display_name(classification.label)

    return label_display_name(classification.label)


# Gom dữ liệu đã có của một cặp CV và tin, làm sạch trước khi gửi LLM.
def build_input(
    cv: CV,
    job: Job,
    match: JobMatch,
    database_session: Session,
) -> tuple[match_explanation.ExplanationInput, list[str]]:
    personal_values = get_personal_values(cv, database_session)

    extraction = database_session.scalar(
        select(CVExtraction).where(CVExtraction.cv_id == cv.id)
    )

    summary = extraction.professional_summary if extraction else None
    positions = match_explanation.pick_positions(
        extraction.experience if extraction else None
    )
    degrees = match_explanation.pick_degrees(
        extraction.education if extraction else None
    )

    data = match_explanation.ExplanationInput(
        overall_score=match.overall_score,
        semantic_score=match.semantic_score,
        skill_score=match.skill_score,
        matched_skills=list(match.matched_skills or []),
        missing_skills=list(match.missing_skills or []),
        cv_industry=get_cv_industry(cv, database_session),
        job_industry=get_job_industry(job, database_session),
        cv_summary=match_explanation.sanitize_text(
            summary,
            personal_values,
            match_explanation.MAX_SUMMARY_LENGTH,
        ),
        cv_positions=match_explanation.sanitize_items(
            positions,
            personal_values,
        ),
        cv_degrees=match_explanation.sanitize_items(degrees, personal_values),
        job_title=match_explanation.sanitize_text(
            job.title,
            [],
            match_explanation.MAX_JOB_TITLE_LENGTH,
        ),
        job_requirements=match_explanation.sanitize_text(
            job.requirements,
            [],
            match_explanation.MAX_JOB_REQUIREMENTS_LENGTH,
        ),
    )

    return data, personal_values


# Gọi LLM để viết lời giải thích. Trả về None nếu lỗi hoặc kết quả không dùng
# được. Không ghi nội dung CV vào log.
def generate_explanation(
    data: match_explanation.ExplanationInput,
    personal_values: list[str],
) -> str | None:
    try:
        text = llm_client.generate_text(
            match_explanation.SYSTEM_PROMPT,
            match_explanation.build_user_prompt(data),
        )
    except llm_client.LLMError as error:
        logger.warning("Không sinh được lời giải thích: %s", error)
        return None
    except Exception:
        # Lỗi bất ngờ cũng không được làm hỏng trang xem điểm.
        logger.exception("Lỗi bất ngờ khi sinh lời giải thích")
        return None

    return match_explanation.clean_explanation(text, personal_values)


# Lấy lời giải thích đã lưu, chưa có thì sinh mới rồi lưu lại.
# force=True để sinh lại dù đã có.
def get_or_create_explanation(
    cv: CV,
    job: Job,
    match: JobMatch,
    database_session: Session,
    force: bool = False,
) -> ExplanationResult:
    if match.explanation and not force:
        return ExplanationResult(STATUS_READY, match.explanation)

    if not llm_client.is_configured():
        return ExplanationResult(
            STATUS_UNAVAILABLE,
            match.explanation,
            MESSAGE_UNAVAILABLE,
        )

    data, personal_values = build_input(cv, job, match, database_session)
    explanation = generate_explanation(data, personal_values)

    if not explanation:
        # Giữ lời giải thích cũ nếu có, để ứng viên vẫn đọc được.
        return ExplanationResult(
            STATUS_FAILED,
            match.explanation,
            MESSAGE_FAILED,
        )

    match.explanation = explanation

    return ExplanationResult(STATUS_READY, explanation)
