import math
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import explanation_service, industry_filter, match_service
from app.database import get_db
from app.dependencies import candidate_required
from app.industry_labels import label_display_name
from app.models import CV, CandidateProfile, Job, JobMatch, User
from app.schemas import (
    IndustryFilterResponse,
    IndustryLabelResponse,
    JobMatchExplanationResponse,
    JobMatchResponse,
    JobRecommendationListResponse,
    JobRecommendationResponse,
)


router = APIRouter(
    prefix="/candidate",
    tags=["Job Matching"],
)


# Ứng viên phải có hồ sơ trước khi xem điểm phù hợp.
def get_candidate_profile(
    current_user: User,
    database_session: Session,
) -> CandidateProfile:
    profile = database_session.scalar(
        select(CandidateProfile).where(
            CandidateProfile.user_id == current_user.id
        )
    )

    if not profile:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cần tạo hồ sơ ứng viên trước khi xem điểm phù hợp",
        )

    return profile


# Mỗi ứng viên chỉ giữ một CV nên luôn lấy CV của hồ sơ đang đăng nhập.
# Đây cũng là chỗ bảo đảm ứng viên không xem được kết quả của CV người khác.
def get_current_cv(
    profile: CandidateProfile,
    database_session: Session,
) -> CV:
    cv = database_session.scalar(
        select(CV).where(CV.candidate_profile_id == profile.id)
    )

    if not cv:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chưa có CV nào được tải lên",
        )

    return cv


# Chỉ chấm điểm với tin đang tuyển của nhà tuyển dụng còn hoạt động,
# giống hệt điều kiện của phần việc làm công khai và phần ứng tuyển.
def get_open_job(job_id: int, database_session: Session) -> Job:
    job = database_session.scalar(
        match_service.select_open_jobs(select(Job)).where(Job.id == job_id)
    )

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy công việc đang tuyển",
        )

    return job


# Lấy CV của ứng viên đang đăng nhập, dùng chung cho mọi endpoint bên dưới.
def get_own_cv(
    current_user: User,
    database_session: Session,
) -> CV:
    profile = get_candidate_profile(current_user, database_session)

    return get_current_cv(profile, database_session)


# Gộp một kết quả so khớp và tin tuyển dụng thành dữ liệu trả về.
def create_recommendation_response(
    match: JobMatch,
    job: Job,
    company_name: str,
) -> JobRecommendationResponse:
    return JobRecommendationResponse(
        job_id=job.id,
        title=job.title,
        company_name=company_name,
        location=job.location,
        employment_type=job.employment_type,
        semantic_score=match.semantic_score,
        skill_score=match.skill_score,
        overall_score=match.overall_score,
        matched_skills=list(match.matched_skills or []),
        missing_skills=list(match.missing_skills or []),
        model_name=match.model_name,
        created_at=match.created_at,
    )


# Chuyển kết quả lọc theo nhóm ngành thành dữ liệu trả về.
def create_filter_response(
    result: industry_filter.FilterResult,
) -> IndustryFilterResponse:
    return IndustryFilterResponse(
        applied=result.applied,
        reason=result.reason,
        labels=[
            IndustryLabelResponse(
                label=label,
                label_name=label_display_name(label),
            )
            for label in result.labels
        ],
        total_jobs=result.total_jobs,
        kept_jobs=len(result.jobs),
    )


# Đọc một trang của danh sách gợi ý đã lưu và chuyển thành dữ liệu trả về.
# Danh sách chỉ gồm các tin qua được bộ lọc nhóm ngành, nếu bộ lọc bật.
def build_recommendation_list(
    cv: CV,
    database_session: Session,
    page: int,
    page_size: int,
) -> JobRecommendationListResponse:
    filter_result = match_service.get_filtered_open_jobs(cv, database_session)

    allowed_job_ids = (
        {job.id for job in filter_result.jobs}
        if filter_result.applied
        else None
    )

    total = match_service.count_recommendations(
        cv,
        database_session,
        allowed_job_ids,
    )

    rows = match_service.get_recommendations(
        cv,
        database_session,
        page_size,
        allowed_job_ids,
        offset=(page - 1) * page_size,
    )

    items = [
        create_recommendation_response(match, job, company_name)
        for match, job, company_name in rows
    ]

    return JobRecommendationListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=max(1, math.ceil(total / page_size)),
        industry_filter=create_filter_response(filter_result),
    )


# Tham số phân trang chung của hai API gợi ý. limit là tên cũ của page_size,
# vẫn nhận để không làm hỏng chỗ đang dùng.
PageQuery = Annotated[int, Query(ge=1)]
PageSizeQuery = Annotated[
    int,
    Query(ge=1, le=match_service.MAX_RECOMMENDATION_LIMIT),
]
LimitQuery = Annotated[
    int | None,
    Query(ge=1, le=match_service.MAX_RECOMMENDATION_LIMIT),
]


# Xem điểm phù hợp giữa CV của mình và một tin tuyển dụng.
# Đã chấm rồi thì trả về kết quả đã lưu, chưa có thì chấm và lưu lại.
@router.get(
    "/jobs/{job_id}/match",
    response_model=JobMatchResponse,
)
def read_job_match(
    job_id: int,
    current_user: Annotated[User, Depends(candidate_required)],
    database_session: Annotated[Session, Depends(get_db)],
) -> JobMatch:
    cv = get_own_cv(current_user, database_session)
    job = get_open_job(job_id, database_session)

    saved_match = match_service.find_saved_match(
        cv.id,
        job.id,
        database_session,
    )

    if saved_match:
        return saved_match

    match = match_service.run_match(cv, job, database_session)

    database_session.commit()
    database_session.refresh(match)

    return match


# Chấm lại điểm phù hợp cho một cặp CV và tin, kết quả mới đè kết quả cũ.
# Dùng khi tin tuyển dụng được sửa nội dung hoặc khi đổi cách tính.
@router.post(
    "/jobs/{job_id}/match",
    response_model=JobMatchResponse,
)
def rerun_job_match(
    job_id: int,
    current_user: Annotated[User, Depends(candidate_required)],
    database_session: Annotated[Session, Depends(get_db)],
) -> JobMatch:
    cv = get_own_cv(current_user, database_session)
    job = get_open_job(job_id, database_session)

    match = match_service.run_match(cv, job, database_session)

    database_session.commit()
    database_session.refresh(match)

    return match


# Lấy kết quả so khớp đã lưu của một cặp CV và tin, chưa có thì chấm ngay.
def get_or_run_match(cv: CV, job: Job, database_session: Session) -> JobMatch:
    saved_match = match_service.find_saved_match(
        cv.id,
        job.id,
        database_session,
    )

    if saved_match:
        return saved_match

    return match_service.run_match(cv, job, database_session)


# Sinh hoặc đọc lời giải thích, lưu lại rồi chuyển thành dữ liệu trả về.
def build_explanation_response(
    job_id: int,
    current_user: User,
    database_session: Session,
    force: bool,
) -> JobMatchExplanationResponse:
    cv = get_own_cv(current_user, database_session)
    job = get_open_job(job_id, database_session)
    match = get_or_run_match(cv, job, database_session)

    result = explanation_service.get_or_create_explanation(
        cv,
        job,
        match,
        database_session,
        force=force,
    )

    database_session.commit()

    return JobMatchExplanationResponse(
        job_id=job.id,
        status=result.status,
        explanation=result.explanation,
        message=result.message,
    )


# Lời giải thích bằng LLM cho điểm phù hợp với một tin.
# Đã có thì trả về bản đã lưu, chưa có thì sinh mới và lưu lại.
# Thiếu key hoặc LLM lỗi vẫn trả 200 kèm trạng thái để giao diện báo nhẹ.
@router.get(
    "/jobs/{job_id}/match/explanation",
    response_model=JobMatchExplanationResponse,
)
def read_job_match_explanation(
    job_id: int,
    current_user: Annotated[User, Depends(candidate_required)],
    database_session: Annotated[Session, Depends(get_db)],
) -> JobMatchExplanationResponse:
    return build_explanation_response(
        job_id,
        current_user,
        database_session,
        force=False,
    )


# Sinh lại lời giải thích, dùng khi ứng viên bấm "Tạo lại".
@router.post(
    "/jobs/{job_id}/match/explanation",
    response_model=JobMatchExplanationResponse,
)
def rerun_job_match_explanation(
    job_id: int,
    current_user: Annotated[User, Depends(candidate_required)],
    database_session: Annotated[Session, Depends(get_db)],
) -> JobMatchExplanationResponse:
    return build_explanation_response(
        job_id,
        current_user,
        database_session,
        force=True,
    )


# Các việc làm phù hợp nhất với CV hiện tại, sắp theo điểm giảm dần.
# Danh sách được tạo sẵn ngay khi tải CV lên, nên ở đây chỉ đọc kết quả.
# Trường hợp chưa có kết quả nào, ví dụ tin mới đăng sau khi tải CV, thì
# chấm bổ sung rồi mới trả về.
@router.get(
    "/job-recommendations",
    response_model=JobRecommendationListResponse,
)
def read_job_recommendations(
    current_user: Annotated[User, Depends(candidate_required)],
    database_session: Annotated[Session, Depends(get_db)],
    page: PageQuery = 1,
    page_size: PageSizeQuery = match_service.DEFAULT_RECOMMENDATION_LIMIT,
    limit: LimitQuery = None,
) -> JobRecommendationListResponse:
    cv = get_own_cv(current_user, database_session)
    size = limit or page_size

    result = build_recommendation_list(cv, database_session, page, size)

    # Bộ lọc có thể vừa phân loại thêm tin mới, cần lưu lại.
    database_session.commit()

    # Xét theo tổng chứ không theo trang hiện tại, để mở một trang vượt quá
    # số trang không làm hệ thống chấm lại.
    if result.total:
        return result

    match_service.run_matches_for_open_jobs(cv, database_session)
    database_session.commit()

    return build_recommendation_list(cv, database_session, page, size)


# Chấm lại toàn bộ tin đang tuyển với CV hiện tại rồi trả về danh sách mới.
# Dùng khi ứng viên bấm làm mới gợi ý.
@router.post(
    "/job-recommendations",
    response_model=JobRecommendationListResponse,
)
def rerun_job_recommendations(
    current_user: Annotated[User, Depends(candidate_required)],
    database_session: Annotated[Session, Depends(get_db)],
    page: PageQuery = 1,
    page_size: PageSizeQuery = match_service.DEFAULT_RECOMMENDATION_LIMIT,
    limit: LimitQuery = None,
) -> JobRecommendationListResponse:
    cv = get_own_cv(current_user, database_session)

    match_service.run_matches_for_open_jobs(cv, database_session)
    database_session.commit()

    return build_recommendation_list(cv, database_session, page, limit or page_size)
