"""Biến văn bản CV thành vector đầu vào cho mô hình phân loại nhóm ngành.

Mô hình Sentence Transformers đang dùng chỉ đọc khoảng 128 token đầu tiên
của mỗi đoạn văn bản, tức chưa tới 100 từ. Nếu đưa nguyên CV vào thì phần
lớn nội dung bị bỏ qua. Vì vậy CV được chia thành nhiều đoạn ngắn, mỗi đoạn
sinh một vector, rồi lấy trung bình các vector làm vector của cả CV.

Script huấn luyện và module dự đoán cùng dùng file này, nên vector lúc dự
đoán được tạo giống hệt lúc huấn luyện.
"""

import math

from app import embedding
from app.industry_text import clean_classifier_text


# Số từ trong mỗi đoạn, khoảng 100 đến 130 token với mô hình đang dùng.
WORDS_PER_CHUNK = 80

# Chỉ lấy tối đa chừng này đoạn đầu CV, đủ bao phủ khoảng 640 từ.
MAX_CHUNKS = 8


# Chia văn bản thành các đoạn liên tiếp, mỗi đoạn tối đa WORDS_PER_CHUNK từ.
def split_into_chunks(
    text: str | None,
    words_per_chunk: int = WORDS_PER_CHUNK,
    max_chunks: int = MAX_CHUNKS,
) -> list[str]:
    words = clean_classifier_text(text).split()

    chunks = [
        " ".join(words[start:start + words_per_chunk])
        for start in range(0, len(words), words_per_chunk)
    ]

    return chunks[:max_chunks]


# Trung bình cộng các vector rồi chuẩn hóa về độ dài 1.
def average_vectors(vectors: list[list[float]]) -> list[float]:
    size = len(vectors[0])
    mean = [
        sum(vector[index] for vector in vectors) / len(vectors)
        for index in range(size)
    ]
    length = math.sqrt(sum(value * value for value in mean))

    if length == 0.0:
        return mean

    return [value / length for value in mean]


# Sinh vector cho nhiều CV cùng lúc.
# Trả về None nếu mô hình embedding không dùng được, khi đó bên gọi tự
# quyết định bỏ qua bước phân loại.
def embed_documents(texts: list[str | None]) -> list[list[float]] | None:
    if not texts:
        return []

    # CV rỗng vẫn cần một đoạn để giữ đúng thứ tự kết quả.
    chunk_lists = [split_into_chunks(text) or [""] for text in texts]
    flat_chunks = [chunk for chunks in chunk_lists for chunk in chunks]

    vectors = embedding.encode_texts(flat_chunks)

    if len(vectors) != len(flat_chunks):
        return None

    results: list[list[float]] = []
    position = 0

    for chunks in chunk_lists:
        document_vectors = vectors[position:position + len(chunks)]
        position += len(chunks)
        results.append(average_vectors(document_vectors))

    return results


# Tên mô hình embedding đang thực sự dùng được, None nếu chỉ có cách dự phòng.
def get_embedding_model_name() -> str | None:
    name = embedding.get_model_name()

    return None if name == embedding.FALLBACK_MODEL_NAME else name


# Tên mô hình embedding kèm cách chia đoạn, None nếu chỉ có cách dự phòng.
# Vector (và điểm tính từ vector) do cấu hình khác nhau tạo ra không so được
# với nhau, nên tên này dùng để kiểm tra vector và trọng số đã lưu còn dùng được.
def get_chunked_model_name() -> str | None:
    model_name = get_embedding_model_name()

    if model_name is None:
        return None

    return f"{model_name}#chunks-{WORDS_PER_CHUNK}x{MAX_CHUNKS}"
