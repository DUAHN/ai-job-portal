"""Lưu sẵn vector ngữ nghĩa của tin tuyển dụng trong bảng job_embeddings.

Trước đây mỗi lần chấm điểm, mô hình phải sinh lại vector cho mọi tin, nên
số tin càng nhiều thì tải CV lên càng chậm. Nay vector của tin được sinh một
lần, lần đầu tin được đem ra chấm, rồi lưu lại. Lần sau chỉ cần sinh vector
cho CV rồi nhân với các vector đã lưu.

Văn bản được chia đoạn giống bộ phân loại nhóm ngành (app/industry_features.py):
mỗi đoạn khoảng 80 từ, tối đa 8 đoạn, lấy trung bình các vector. Mô hình chỉ
đọc khoảng 128 token đầu mỗi đoạn, nên cách này dùng được phần lớn nội dung
tin thay vì chỉ vài câu đầu.

Vector lưu kèm tên mô hình và cách chia đoạn. Đổi mô hình hoặc cách chia thì
vector cũ bị bỏ qua và được tính lại. Nhà tuyển dụng sửa tin thì vector bị xóa.

Chưa dùng được mô hình embedding (ví dụ khi kiểm thử) thì các hàm trả về None,
phần chấm điểm quay về cách tính cũ (app/embedding.py).
"""

import numpy as np
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app import industry_features
from app.job_skills import build_job_text
from app.models import Job, JobEmbedding


# Số tin sinh vector trong một lượt, tránh dồn quá nhiều đoạn văn bản vào bộ
# nhớ cùng lúc khi hệ thống phải tính cho nhiều tin cũ.
EMBEDDING_BATCH_SIZE = 64

VECTOR_DTYPE = np.float32


# Tên cấu hình đang dùng, lưu vào job_embeddings.model_name.
# None nếu mô hình embedding không dùng được.
def current_model_name() -> str | None:
    model_name = industry_features.get_embedding_model_name()

    if model_name is None:
        return None

    return (
        f"{model_name}"
        f"#chunks-{industry_features.WORDS_PER_CHUNK}x{industry_features.MAX_CHUNKS}"
    )


def is_available() -> bool:
    return current_model_name() is not None


def to_bytes(vector: list[float]) -> bytes:
    return np.asarray(vector, dtype=VECTOR_DTYPE).tobytes()


def from_bytes(data: bytes) -> np.ndarray:
    return np.frombuffer(data, dtype=VECTOR_DTYPE)


# Văn bản đại diện của tin, giống văn bản dùng để chấm điểm.
def job_text(job: Job) -> str:
    return build_job_text(job.title, job.description, job.requirements)


# Xóa vector của một tin, dùng khi nhà tuyển dụng sửa nội dung tin.
def delete_job_embedding(job_id: int, database_session: Session) -> None:
    database_session.execute(
        delete(JobEmbedding).where(JobEmbedding.job_id == job_id)
    )
    database_session.flush()


# Vector của một văn bản bất kỳ (ví dụ CV), cùng cách chia đoạn với tin.
def embed_text(text: str | None) -> np.ndarray | None:
    vectors = industry_features.embed_documents([text])

    if not vectors:
        return None

    return np.asarray(vectors[0], dtype=VECTOR_DTYPE)


# Vector của các tin, theo job_id. Tin chưa có vector, hoặc vector do cấu hình
# khác tính, thì được sinh lại và lưu. Trả về None nếu không dùng được mô hình.
def get_job_vectors(
    jobs: list[Job],
    database_session: Session,
) -> dict[int, np.ndarray] | None:
    model_name = current_model_name()

    if model_name is None:
        return None

    if not jobs:
        return {}

    saved: dict[int, JobEmbedding] = {}
    job_ids = [job.id for job in jobs]

    # Đọc theo từng nhóm để câu lệnh SQL không có quá nhiều tham số.
    for start in range(0, len(job_ids), 500):
        part = job_ids[start:start + 500]

        for item in database_session.scalars(
            select(JobEmbedding).where(JobEmbedding.job_id.in_(part))
        ):
            saved[item.job_id] = item

    pending = [
        job
        for job in jobs
        if job.id not in saved or saved[job.id].model_name != model_name
    ]

    for start in range(0, len(pending), EMBEDDING_BATCH_SIZE):
        batch = pending[start:start + EMBEDDING_BATCH_SIZE]
        vectors = industry_features.embed_documents([job_text(job) for job in batch])

        if vectors is None:
            return None

        for job, vector in zip(batch, vectors):
            item = saved.get(job.id)

            if item is None:
                item = JobEmbedding(job_id=job.id)
                database_session.add(item)
                saved[job.id] = item

            item.vector = to_bytes(vector)
            item.model_name = model_name

        database_session.flush()

    return {job.id: from_bytes(saved[job.id].vector) for job in jobs}


# Độ tương đồng cosine giữa CV và từng tin, trong khoảng 0 đến 1, cùng thứ tự
# với jobs. Các vector đều đã chuẩn hóa độ dài 1 nên cosine là tích vô hướng.
# Trả về None nếu không dùng được mô hình, bên gọi tự dùng cách tính cũ.
def similarity_scores(
    source_text: str | None,
    jobs: list[Job],
    database_session: Session,
) -> list[float] | None:
    if not jobs:
        return []

    job_vectors = get_job_vectors(jobs, database_session)

    if job_vectors is None:
        return None

    if not (source_text or "").strip():
        return [0.0] * len(jobs)

    source_vector = embed_text(source_text)

    if source_vector is None:
        return None

    matrix = np.vstack([job_vectors[job.id] for job in jobs])
    scores = np.clip(matrix @ source_vector, 0.0, 1.0)

    return [float(score) for score in scores]
