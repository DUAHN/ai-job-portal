"""Phân loại nhóm ngành cho CV và lưu kết quả vào bảng cv_classifications.

Lớp nối giữa module dự đoán (app/industry_classifier.py) và database, để
router CV và phần đề xuất việc làm cùng dùng một chỗ.
"""

from datetime import datetime, timezone

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app import config, industry_classifier
from app.models import CV, CVClassification


# Xóa kết quả phân loại của một CV, dùng khi CV bị thay hoặc bị xóa.
def delete_classification(cv_id: int, database_session: Session) -> None:
    database_session.execute(
        delete(CVClassification).where(CVClassification.cv_id == cv_id)
    )
    database_session.flush()


# Độ tin cậy có đạt ngưỡng INDUSTRY_FILTER_MIN_CONFIDENCE không. Dưới ngưỡng
# thì coi như chưa xác định rõ ngành: không lọc tin theo ngành, giao diện và
# lời giải thích không nêu ngành đứng đầu như một kết luận.
def is_confident(classification: CVClassification) -> bool:
    return classification.confidence >= config.INDUSTRY_FILTER_MIN_CONFIDENCE


# Kết quả phân loại đang lưu của một CV.
def get_classification(
    cv_id: int,
    database_session: Session,
) -> CVClassification | None:
    return database_session.scalar(
        select(CVClassification).where(CVClassification.cv_id == cv_id)
    )


# Phân loại CV và lưu kết quả mới nhất, bản cũ bị thay thế.
# Trả về None nếu không phân loại được, khi đó kết quả cũ cũng bị xóa để
# không còn nhãn sai của nội dung trước.
def run_classification(
    cv: CV,
    database_session: Session,
) -> CVClassification | None:
    delete_classification(cv.id, database_session)

    result = industry_classifier.classify_text(cv.extracted_text)

    if result is None:
        return None

    classification = CVClassification(
        cv_id=cv.id,
        label=result["label"],
        confidence=result["confidence"],
        top_labels=result["top_labels"],
        model_name=result["model_name"],
        classified_at=datetime.now(timezone.utc),
    )

    database_session.add(classification)
    database_session.flush()

    return classification
