"""Lọc trước tin tuyển dụng theo nhóm ngành của CV.

Quy tắc lọc (các ngưỡng nằm trong app/config.py):

1. CV phải có kết quả phân loại.
2. CV có độ tin cậy đạt INDUSTRY_FILTER_MIN_CONFIDENCE (mặc định 0.5) thì lấy
   2 ngành cao nhất. CV chưa đạt thì lấy các ngành cao nhất cho tới khi tổng xác
   suất cộng dồn đạt INDUSTRY_FILTER_CUMULATIVE_PROB (mặc định 0.8), tối đa
   INDUSTRY_FILTER_MAX_LABELS ngành. Tổng vẫn chưa đạt thì CV quá mơ hồ, không lọc.
   Mỗi ngành của CV và 2 ngành cao nhất của từng tin được mở rộng thành mọi nhãn
   cùng nhóm cha (ví dụ Java và .NET cùng nhóm Công nghệ thông tin). Tin được giữ
   nếu hai tập này có ít nhất một nhãn chung.
3. Tin chưa phân loại được (quá ít chữ) luôn được giữ, không loại oan.
4. Lọc xong còn ít hơn INDUSTRY_FILTER_MIN_JOBS tin thì bỏ lọc, chấm toàn bộ.

Ngành của tin được đoán bằng mô hình nhóm nghề riêng cho tin tuyển dụng
(app/job_classifier.py, học từ bộ VietJobs). Hai nhóm nghề cao nhất của tin
được đổi sang các ngành CV tương ứng (app/job_domains.py) rồi mới so với CV;
nếu một trong hai nhóm không có ngành CV tương ứng thì tin luôn được giữ.
Chưa có mô hình nhóm nghề thì dùng mô hình ngành của CV để đoán ngành của tin
như trước.

Kết quả lưu vào bảng job_classifications để không phải tính lại. Tin bị sửa
nội dung hoặc mô hình đổi thì tin được phân loại lại. Mô hình phân loại đọc
thẳng vector đã lưu của tin (app/job_embeddings.py), cũng là vector dùng để
chấm điểm ngữ nghĩa, nên mỗi tin chỉ phải sinh vector một lần.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone

import numpy as np
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app import (
    classification_service,
    config,
    industry_classifier,
    job_classifier,
    job_embeddings,
)
from app.industry_labels import expand_to_groups
from app.job_domains import cv_labels_for_domains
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


# Xóa nhóm ngành của một tin, dùng khi nhà tuyển dụng sửa nội dung tin.
def delete_job_classification(job_id: int, database_session: Session) -> None:
    database_session.execute(
        delete(JobClassification).where(JobClassification.job_id == job_id)
    )
    database_session.flush()


# Chọn các ngành của CV dùng để lọc từ top_labels (đã xếp xác suất giảm dần).
#
# CV rõ ngành (confident): lấy top_count ngành đầu. CV chưa rõ ngành: lấy các
# ngành đầu cho tới khi tổng xác suất đạt cumulative_prob, tối đa max_labels
# ngành. Bản ghi cũ chỉ lưu ít ngành hơn thì có thể không đủ để đạt mức này, khi
# đó trả None (không lọc) thay vì lọc theo một phần nhỏ xác suất.
# Tách riêng để script đo (ml/evaluate_cumulative_filter.py) dùng đúng quy tắc này.
def pick_labels(
    top_labels: list[dict[str, object]],
    confident: bool,
    top_count: int,
    cumulative_prob: float,
    max_labels: int,
) -> list[str] | None:
    if confident:
        return [str(item["label"]) for item in top_labels[:top_count]]

    chosen: list[str] = []
    total = 0.0

    for item in top_labels[:max_labels]:
        chosen.append(str(item["label"]))
        total += float(item["confidence"])

        if total >= cumulative_prob:
            return chosen

    return None


# Các ngành của CV dùng để lọc theo cấu hình hiện tại. None là chưa đủ rõ để lọc.
def select_cv_labels(classification) -> list[str] | None:
    return pick_labels(
        classification.top_labels or [],
        classification_service.is_confident(classification),
        config.INDUSTRY_FILTER_TOP_LABELS,
        config.INDUSTRY_FILTER_CUMULATIVE_PROB,
        config.INDUSTRY_FILTER_MAX_LABELS,
    )


# Mô hình dùng để phân loại tin và hàm dự đoán từ vector tương ứng. Ưu tiên mô
# hình nhóm nghề riêng cho tin; chưa có thì dùng mô hình ngành của CV.
def active_job_model():
    job_model = job_classifier.load_classifier()

    if job_model is not None:
        return job_model, job_classifier.classify_vectors

    cv_model = industry_classifier.load_classifier()

    if cv_model is not None:
        return cv_model, industry_classifier.classify_vectors

    return None, None


# Các ngành CV mà một tin khớp. Nhãn do mô hình nhóm nghề đoán được đổi sang
# ngành CV; nhãn do mô hình CV đoán thì dùng thẳng. None là luôn giữ tin.
def job_cv_labels(item: JobClassification, count: int) -> set[str] | None:
    top = [str(entry["label"]) for entry in (item.top_labels or [])[:count]]

    if job_classifier.is_job_model_name(item.model_name):
        return cv_labels_for_domains(top)

    return expand_to_groups(set(top))


# Bộ lọc giữ tin nếu các ngành của tin có ít nhất một ngành chung với CV.
def keeps_job(job_labels: set[str] | None, cv_labels: set[str]) -> bool:
    return job_labels is None or bool(job_labels & cv_labels)


# Nhóm ngành của các tin. Tin chưa có, hoặc có nhưng do mô hình khác tính, thì
# được phân loại lại cùng lúc trong một lượt. Tin không phân loại được thì
# không có trong kết quả.
def get_job_classifications(
    jobs: list[Job],
    database_session: Session,
) -> dict[int, JobClassification]:
    classifier, classify_vectors = active_job_model()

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

    # Tin quá ít chữ không đủ để đoán nhóm, bỏ qua giống khi phân loại từ văn bản.
    pending = [
        job
        for job in pending
        if industry_classifier.has_enough_text(
            build_job_text(job.title, job.description, job.requirements)
        )
    ]

    if pending:
        # Dùng vector đã lưu của tin, cũng là vector dùng để chấm điểm ngữ
        # nghĩa, nên mỗi tin chỉ sinh vector một lần. Không có vector thì
        # không phân loại được, các tin này được giữ như tin chưa phân loại.
        job_vectors = job_embeddings.get_job_vectors(pending, database_session)
        results = (
            classify_vectors(np.vstack([job_vectors[job.id] for job in pending]))
            if job_vectors is not None
            else [None] * len(pending)
        )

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
    selected = select_cv_labels(classification)

    if selected is None:
        shown = [
            str(item["label"]) for item in classification.top_labels[:top_count]
        ]

        return FilterResult(jobs, False, REASON_LOW_CONFIDENCE, shown, total)

    ordered_labels = selected
    cv_labels = expand_to_groups(set(selected))

    if not industry_classifier.is_available():
        return FilterResult(
            jobs, False, REASON_MODEL_UNAVAILABLE, ordered_labels, total
        )

    job_classes = get_job_classifications(jobs, database_session)

    kept = [
        job
        for job in jobs
        if job.id not in job_classes
        or keeps_job(job_cv_labels(job_classes[job.id], top_count), cv_labels)
    ]

    if len(kept) < min(config.INDUSTRY_FILTER_MIN_JOBS, total):
        return FilterResult(
            jobs, False, REASON_TOO_FEW_JOBS, ordered_labels, total
        )

    return FilterResult(kept, True, REASON_APPLIED, ordered_labels, total)
