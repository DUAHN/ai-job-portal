"""Sinh sẵn vector và đọc sẵn kỹ năng cho mọi tin đang tuyển còn thiếu.

Bình thường không cần chạy: vector và kỹ năng của tin được tạo tự động lần đầu
tin được đem ra chấm điểm. Script này dùng sau khi nạp nhiều tin một lúc (ví dụ
bằng seed_jobs.py), để ứng viên đầu tiên tải CV lên không phải chờ hệ thống xử
lý cả loạt tin mới.

Cách dùng, chạy từ thư mục backend:

    .venv\\Scripts\\python.exe build_job_embeddings.py

Chạy lại chỉ sinh cho tin chưa có vector hoặc vector do mô hình khác tính.
"""

import sys
import time

from sqlalchemy import func, select

from app import job_embeddings, job_skill_cache, match_service
from app.database import SessionLocal, create_database_tables
from app.models import Job, JobEmbedding


def main(session_factory=SessionLocal) -> int:
    create_database_tables()
    model_name = job_embeddings.current_model_name()

    if model_name is None:
        print("Không dùng được mô hình embedding (MATCH_USE_EMBEDDING_MODEL=0 hoặc chưa cài được mô hình).")
        return 1

    with session_factory() as database_session:
        jobs = list(database_session.scalars(match_service.select_open_jobs(select(Job))))
        before = database_session.scalar(
            select(func.count()).select_from(JobEmbedding).where(JobEmbedding.model_name == model_name)
        )

        started = time.perf_counter()
        vectors = job_embeddings.get_job_vectors(jobs, database_session)

        if vectors is None:
            print("Sinh vector thất bại, chưa lưu gì.")
            return 1

        job_skill_cache.get_skills_for_jobs(jobs, database_session)
        database_session.commit()
        seconds = time.perf_counter() - started

    print(f"Tin đang tuyển: {len(jobs)}. Đã có vector trước đó: {before}.")
    print(f"Mô hình: {model_name}. Xong sau {seconds:.1f} giây.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
