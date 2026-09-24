"""Lọc trước tin tuyển dụng theo nhóm ngành của CV.

Quy tắc lọc (các ngưỡng nằm trong app/config.py):

1. CV phải có kết quả phân loại, và độ tin cậy đạt INDUSTRY_FILTER_MIN_CONFIDENCE
   (mặc định 0.5). Chưa đạt thì không lọc, vì mô hình chưa chắc chắn.
2. Lấy 2 ngành cao nhất của CV và 2 ngành cao nhất của từng tin. Tin được giữ
   nếu hai nhóm này có ít nhất một ngành chung.
3. Tin chưa phân loại được (quá ít chữ) luôn được giữ, không loại oan.
4. Lọc xong còn ít hơn INDUSTRY_FILTER_MIN_JOBS tin thì bỏ lọc, chấm toàn bộ.

Nhóm ngành của tin được dự đoán bằng cùng mô hình với CV, lưu vào bảng
job_classifications để không phải tính lại. Tin bị sửa nội dung hoặc mô hình
được huấn luyện lại thì tin được phân loại lại.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app import classification_service, config, industry_classifier
from app.job_skills import build_job_text
from app.models import CV, Job, JobClassification


# Lý do của quyết định lọc, trả về cho giao diện để giải thích.
REASON_APPLIED = "applied"
REASON_NO_CLASSIFICATION = "no_classification"
REASON_LOW_CONFIDENCE = "low_confidence"
REASON_MODEL_UNAVAILABLE = "model_unavailable"
REASON_TOO_FEW_JOBS = "too_few_jobs"


@dataclass
class FilterResult:
    jobs: list[Job]
    applied: bool
    reason: str
    labels: list[str] = field(default_factory=list)
    total_jobs: int = 0


# Các ngành cao nhất trong danh sách top_labels đã lưu.
def top_label_set(top_labels: list[dict[str, object]] | None, count: int) -> set[str]:
    return {str(item["label"]) for item in (top_labels or [])[:count]}


# Xóa nhóm ngành của một tin, dùng khi nhà tuyển dụng sửa nội dung tin.
def delete_job_classification(job_id: int, database_session: Session) -> None:
    database_session.execute(
        delete(JobClassification).where(JobClassification.job_id == job_id)
    )
    database_session.flush()


# Nhóm ngành của các tin. Tin chưa có, hoặc có nhưng do mô hình cũ tính, thì
# được phân loại lại cùng lúc trong một lượt. Tin không phân loại được thì
# không có trong kết quả.
def get_job_classifications(
    jobs: list[Job],
    database_session: Session,
) -> dict[int, JobClassification]:
    classifier = industry_classifier.load_classifier()

    if classifier is None or not jobs:
        return {}

    saved = {
        item.job_id: item
        for item in database_session.scalars(
            select(JobClassification).where(
                JobClassification.job_id.in_([job.id for job in jobs])
            )
        )
    }

    pending = [
        job
        for job in jobs
        if job.id not in saved or saved[job.id].model_name != classifier.name
    ]

    if pending:
        results = industry_classifier.classify_texts([
            build_job_text(job.title, job.description, job.requirements)
            for job in pending
        ])

        for job, result in zip(pending, results):
            if result is None:
                continue

            item = saved.get(job.id)

            if item is None:
                item = JobClassification(job_id=job.id)
                database_session.add(item)
                saved[job.id] = item

            item.label = result["label"]
            item.confidence = result["confidence"]
            item.top_labels = result["top_labels"]
            item.model_name = result["model_name"]
            item.classified_at = datetime.now(timezone.utc)

        database_session.flush()

    return {
        job_id: item
        for job_id, item in saved.items()
        if item.model_name == classifier.name
    }


# Quyết định có lọc hay không và lọc danh sách tin cho một CV.
def filter_jobs_for_cv(
    cv: CV,
    jobs: list[Job],
    database_session: Session,
) -> FilterResult:
    total = len(jobs)
    classification = classification_service.get_classification(
        cv.id,
        database_session,
    )

    if classification is None:
        return FilterResult(jobs, False, REASON_NO_CLASSIFICATION, [], total)

    top_count = config.INDUSTRY_FILTER_TOP_LABELS
    cv_labels = top_label_set(classification.top_labels, top_count)
    ordered_labels = [
        str(item["label"]) for item in classification.top_labels[:top_count]
    ]

    if classification.confidence < config.INDUSTRY_FILTER_MIN_CONFIDENCE:
        return FilterResult(
            jobs, False, REASON_LOW_CONFIDENCE, ordered_labels, total
        )

    if not industry_classifier.is_available():
        return FilterResult(
            jobs, False, REASON_MODEL_UNAVAILABLE, ordered_labels, total
        )

    job_classes = get_job_classifications(jobs, database_session)

    kept = [
        job
        for job in jobs
        if job.id not in job_classes
        or cv_labels & top_label_set(job_classes[job.id].top_labels, top_count)
    ]

    if len(kept) < min(config.INDUSTRY_FILTER_MIN_JOBS, total):
        return FilterResult(
            jobs, False, REASON_TOO_FEW_JOBS, ordered_labels, total
        )

    return FilterResult(kept, True, REASON_APPLIED, ordered_labels, total)
