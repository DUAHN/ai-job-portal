"""Chấm điểm phù hợp và lưu kết quả vào bảng job_matches.

Đây là lớp nối giữa phần tính toán thuần (app/matching.py) và database.
Cả router CV lẫn router so khớp đều dùng lại các hàm ở đây, nên logic
chấm điểm chỉ nằm ở một chỗ duy nhất.
"""

from datetime import datetime, timezone

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app import config, industry_filter, job_embeddings, job_skill_cache
from app.matching import build_source_text, match_cv_with_jobs
from app.models import (
    CV,
    CVExtraction,
    EmployerProfile,
    Job,
    JobMatch,
    User,
)


# Chấm hai bước (run_matches_for_open_jobs):
#   Bước 1: so vector của CV với vector đã lưu của mọi tin đang tuyển qua bộ
#           lọc nhóm ngành, chỉ là một phép nhân ma trận nên rất nhanh.
#   Bước 2: lấy config.MATCH_TOP_K tin giống nhất, tính điểm kỹ năng, điểm tổng
#           và lưu vào job_matches.
#
# Không dùng được mô hình embedding (vector đã lưu vô nghĩa với cách dự phòng)
# thì làm như cũ: chấm tối đa chừng này tin mới nhất để tải CV không quá chậm.
MAX_JOBS_WITHOUT_EMBEDDING = 100

# Số việc làm gợi ý trả về mặc định.
DEFAULT_RECOMMENDATION_LIMIT = 5
MAX_RECOMMENDATION_LIMIT = 50


# Danh sách kỹ năng đã trích xuất của một CV.
# CV chưa được trích xuất thì trả về danh sách rỗng, khi đó điểm phù hợp
# chỉ dựa vào phần ngữ nghĩa thay vì báo lỗi.
def get_cv_skills(cv: CV, database_session: Session) -> list[str]:
    extraction = database_session.scalar(
        select(CVExtraction).where(CVExtraction.cv_id == cv.id)
    )

    if not extraction:
        return []

    return list(extraction.skills or [])


# Điều kiện một tin được đem ra chấm điểm: tin đang tuyển và nhà tuyển
# dụng còn hoạt động. Giống hệt điều kiện của phần việc làm công khai.
def select_open_jobs(query):
    return query.join(
        EmployerProfile,
        Job.employer_profile_id == EmployerProfile.id,
    ).join(
        User,
        EmployerProfile.user_id == User.id,
    ).where(
        Job.is_active.is_(True),
        User.is_active.is_(True),
    )


# Các tin đang tuyển, tin mới đăng đứng trước. limit None là lấy tất cả.
def get_open_jobs(
    database_session: Session,
    limit: int | None = None,
) -> list[Job]:
    query = (
        select_open_jobs(select(Job))
        .order_by(Job.created_at.desc(), Job.id.desc())
    )

    if limit is not None:
        query = query.limit(limit)

    return list(database_session.scalars(query).all())


# Xóa toàn bộ kết quả so khớp của một CV.
# Dùng khi nội dung CV thay đổi nên kết quả cũ không còn đúng.
def delete_matches(cv_id: int, database_session: Session) -> None:
    database_session.execute(
        delete(JobMatch).where(JobMatch.cv_id == cv_id)
    )
    database_session.flush()


# Tìm kết quả đã lưu của một cặp CV và tin tuyển dụng.
def find_saved_match(
    cv_id: int,
    job_id: int,
    database_session: Session,
) -> JobMatch | None:
    return database_session.scalar(
        select(JobMatch).where(
            JobMatch.cv_id == cv_id,
            JobMatch.job_id == job_id,
        )
    )


# Kết quả chấm mới có khác kết quả đang lưu không.
def result_changed(match: JobMatch, result: dict[str, object]) -> bool:
    return any(
        (
            match.semantic_score != result["semantic_score"],
            match.skill_score != result["skill_score"],
            match.overall_score != result["overall_score"],
            list(match.matched_skills or []) != list(result["matched_skills"]),
            list(match.missing_skills or []) != list(result["missing_skills"]),
        )
    )


# Ghi kết quả chấm điểm của một cặp CV và tin.
# Mỗi cặp chỉ giữ một kết quả mới nhất nên bản cũ được ghi đè.
def save_match(
    cv_id: int,
    job_id: int,
    result: dict[str, object],
    database_session: Session,
) -> JobMatch:
    match = find_saved_match(cv_id, job_id, database_session)

    if match is None:
        match = JobMatch(cv_id=cv_id, job_id=job_id)
        database_session.add(match)
    elif result_changed(match, result):
        # Điểm đã đổi thì lời giải thích cũ không còn đúng, xóa để sinh lại.
        match.explanation = None

    match.semantic_score = result["semantic_score"]
    match.skill_score = result["skill_score"]
    match.overall_score = result["overall_score"]
    match.matched_skills = result["matched_skills"]
    match.missing_skills = result["missing_skills"]
    match.model_name = result["model_name"]
    match.created_at = datetime.now(timezone.utc)

    return match


# Chuyển một tin tuyển dụng thành dữ liệu mà phần tính toán cần.
def build_job_input(job: Job) -> dict[str, str | None]:
    return {
        "title": job.title,
        "description": job.description,
        "requirements": job.requirements,
    }


# Độ tương đồng ngữ nghĩa giữa CV và các tin, dùng vector đã lưu của tin
# (app/job_embeddings.py). None nếu chưa dùng được mô hình embedding, khi đó
# app/matching.py tự tính bằng cách cũ.
def get_semantic_values(
    cv: CV,
    jobs: list[Job],
    cv_skills: list[str],
    database_session: Session,
) -> list[float] | None:
    return job_embeddings.similarity_scores(
        build_source_text(cv.extracted_text, cv_skills),
        jobs,
        database_session,
    )


# Chấm một CV với nhiều tin cùng lúc rồi lưu tất cả kết quả.
# Chấm theo lô nhanh hơn nhiều so với gọi từng tin một, vì mô hình sinh
# vector cho cả danh sách trong một lần.
#
# semantic_values là độ tương đồng đã tính ở bước 1 của chấm hai bước, để
# khỏi tính lại. Không truyền thì tự tính.
def run_matches(
    cv: CV,
    jobs: list[Job],
    database_session: Session,
    cv_skills: list[str] | None = None,
    semantic_values: list[float] | None = None,
) -> list[JobMatch]:
    if not jobs:
        return []

    skills = (
        cv_skills
        if cv_skills is not None
        else get_cv_skills(cv, database_session)
    )

    if semantic_values is None:
        semantic_values = get_semantic_values(cv, jobs, skills, database_session)

    results = match_cv_with_jobs(
        cv.extracted_text,
        skills,
        [build_job_input(job) for job in jobs],
        semantic_values=semantic_values,
        model_name=job_embeddings.current_model_name(),
        job_skill_lists=job_skill_cache.get_skills_for_jobs(
            jobs,
            database_session,
        ),
    )

    return [
        save_match(cv.id, job.id, result, database_session)
        for job, result in zip(jobs, results)
    ]


# Chấm một CV với đúng một tin tuyển dụng.
def run_match(
    cv: CV,
    job: Job,
    database_session: Session,
    cv_skills: list[str] | None = None,
) -> JobMatch:
    return run_matches(cv, [job], database_session, cv_skills)[0]


# Các tin đang tuyển sau khi lọc theo nhóm ngành của CV.
# Kết quả kèm thông tin có lọc hay không để giao diện giải thích.
def get_filtered_open_jobs(
    cv: CV,
    database_session: Session,
) -> industry_filter.FilterResult:
    jobs = get_open_jobs(database_session)

    return industry_filter.filter_jobs_for_cv(cv, jobs, database_session)


# Bước 1 của chấm hai bước: chọn các tin sẽ được chấm đầy đủ.
# Trả về (các tin được chọn, độ tương đồng của chúng). Độ tương đồng None nghĩa
# là không dùng được mô hình embedding, khi đó chọn các tin mới nhất như cũ.
# Tin giống nhau bằng điểm thì tin mới hơn đứng trước, vì jobs đã xếp theo
# thời gian đăng và sorted giữ nguyên thứ tự của các phần tử bằng nhau.
def select_jobs_to_score(
    cv: CV,
    jobs: list[Job],
    cv_skills: list[str],
    database_session: Session,
) -> tuple[list[Job], list[float] | None]:
    semantic_values = get_semantic_values(cv, jobs, cv_skills, database_session)

    if semantic_values is None:
        return jobs[:MAX_JOBS_WITHOUT_EMBEDDING], None

    ranked = sorted(
        range(len(jobs)),
        key=lambda index: semantic_values[index],
        reverse=True,
    )[:config.MATCH_TOP_K]

    return (
        [jobs[index] for index in ranked],
        [semantic_values[index] for index in ranked],
    )


# Chấm một CV với các tin đang tuyển thuộc nhóm ngành phù hợp, theo hai bước
# mô tả ở đầu file. Dùng khi ứng viên vừa tải CV lên và khi bấm làm mới gợi ý.
def run_matches_for_open_jobs(
    cv: CV,
    database_session: Session,
    cv_skills: list[str] | None = None,
) -> list[JobMatch]:
    jobs = get_filtered_open_jobs(cv, database_session).jobs
    skills = (
        cv_skills
        if cv_skills is not None
        else get_cv_skills(cv, database_session)
    )

    selected, semantic_values = select_jobs_to_score(
        cv,
        jobs,
        skills,
        database_session,
    )

    return run_matches(
        cv,
        selected,
        database_session,
        skills,
        semantic_values=semantic_values,
    )


# Các việc làm phù hợp nhất với một CV, kèm tên doanh nghiệp.
# Chỉ lấy tin còn đang tuyển, phòng trường hợp tin bị tạm dừng sau khi
# kết quả đã được lưu.
#
# allowed_job_ids giới hạn trong các tin đã qua bộ lọc nhóm ngành. None là
# không lọc. Nhờ vậy kết quả cũ của tin khác ngành, ví dụ tin ứng viên từng
# mở xem riêng, không lọt vào danh sách đề xuất.
#
# offset dùng cho phân trang: bỏ qua chừng này tin điểm cao hơn.
def get_recommendations(
    cv: CV,
    database_session: Session,
    limit: int = DEFAULT_RECOMMENDATION_LIMIT,
    allowed_job_ids: set[int] | None = None,
    offset: int = 0,
) -> list[tuple[JobMatch, Job, str]]:
    query = recommendation_filters(
        select(JobMatch, Job, EmployerProfile.company_name)
        .join(Job, JobMatch.job_id == Job.id),
        cv,
        allowed_job_ids,
    )

    rows = database_session.execute(
        query
        .order_by(JobMatch.overall_score.desc(), Job.id.desc())
        .offset(offset)
        .limit(limit)
    ).all()

    return [(match, job, company_name) for match, job, company_name in rows]


# Tổng số việc làm gợi ý, cùng điều kiện với get_recommendations.
def count_recommendations(
    cv: CV,
    database_session: Session,
    allowed_job_ids: set[int] | None = None,
) -> int:
    query = recommendation_filters(
        select(func.count(JobMatch.id)).join(Job, JobMatch.job_id == Job.id),
        cv,
        allowed_job_ids,
    )

    return database_session.scalar(query) or 0


# Điều kiện chung của danh sách gợi ý: kết quả của CV này, tin đang tuyển,
# nhà tuyển dụng còn hoạt động, và thuộc các tin đã qua bộ lọc nếu có.
def recommendation_filters(query, cv: CV, allowed_job_ids: set[int] | None):
    query = select_open_jobs(query).where(JobMatch.cv_id == cv.id)

    if allowed_job_ids is not None:
        query = query.where(JobMatch.job_id.in_(allowed_job_ids))

    return query
