"""Mô hình phân loại ngành giả dùng trong kiểm thử.

Không tải Sentence Transformers và không đọc file mô hình thật: hàm sinh
vector được thay bằng hàm băm từ, mô hình là một Logistic Regression nhỏ
huấn luyện ngay trong test và lưu vào thư mục tạm.
"""

import hashlib
import math
import random

import joblib
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from app import config, embedding, industry_classifier, industry_features


FAKE_MODEL_NAME = "fake-embedding-model"
FAKE_DIMENSION = 64

# Mỗi ngành giả có bộ từ vựng riêng.
VOCABULARY = {
    "ACCOUNTANT": ["ketoan", "thue", "hachtoan", "baocao", "congno"],
    "FOOD-AND-BEVERAGES": ["bep", "monan", "thucdon", "nguyenlieu", "nauan"],
    "INFORMATION-TECHNOLOGY": ["python", "java", "api", "database", "server"],
}
COMMON_WORDS = ["kinhnghiem", "congty", "nam", "lamviec", "kynang"]


# Vector giả: băm từng từ vào một vị trí, đếm số lần rồi chuẩn hóa.
def fake_vector(text: str) -> list[float]:
    vector = [0.0] * FAKE_DIMENSION

    for word in text.lower().split():
        index = int(hashlib.md5(word.encode()).hexdigest(), 16) % FAKE_DIMENSION
        vector[index] += 1.0

    length = math.sqrt(sum(value * value for value in vector)) or 1.0

    return [value / length for value in vector]


def install_fake_encoder(monkeypatch) -> None:
    monkeypatch.setattr(
        embedding,
        "encode_texts",
        lambda texts: [fake_vector(text) for text in texts],
    )
    monkeypatch.setattr(embedding, "get_model_name", lambda: FAKE_MODEL_NAME)


# Một đoạn CV giả của một ngành, đủ dài để được phân loại.
def fake_cv_text(label: str, words: int = 40, seed: int = 0) -> str:
    generator = random.Random(f"{label}-{seed}")
    choices = VOCABULARY[label] * 3 + COMMON_WORDS

    lines = [
        " ".join(generator.choice(choices) for _ in range(8))
        for _ in range(max(1, words // 8))
    ]

    return "\n".join(lines)


# Thông tin mô hình giống file do ml/train.py tạo.
def fake_model_info(**overrides) -> dict:
    info = {
        "format_version": industry_classifier.MODEL_FORMAT_VERSION,
        "config": "embedding-logreg",
        "embedding_model": FAKE_MODEL_NAME,
        "words_per_chunk": industry_features.WORDS_PER_CHUNK,
        "max_chunks": industry_features.MAX_CHUNKS,
        "labels": sorted(VOCABULARY),
    }
    info.update(overrides)

    return info


# Huấn luyện mô hình nhỏ trên dữ liệu giả rồi lưu ra file.
# Cần gọi install_fake_encoder trước.
def build_fake_model_file(path, **info_overrides) -> None:
    texts = []
    labels = []

    for label in VOCABULARY:
        for seed in range(10):
            texts.append(fake_cv_text(label, seed=seed))
            labels.append(label)

    pipeline = Pipeline([
        ("classifier", LogisticRegression(C=10.0, max_iter=2000)),
    ])
    pipeline.fit(industry_features.embed_documents(texts), labels)

    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {"info": fake_model_info(**info_overrides), "pipeline": pipeline},
        path,
    )


# Bật phân loại với mô hình giả. Trả về đường dẫn file mô hình.
def enable_fake_classifier(tmp_path, monkeypatch, **info_overrides):
    install_fake_encoder(monkeypatch)

    model_path = tmp_path / "models" / "industry_classifier.joblib"
    build_fake_model_file(model_path, **info_overrides)

    monkeypatch.setattr(config, "INDUSTRY_MODEL_PATH", model_path)
    monkeypatch.setattr(config, "INDUSTRY_CLASSIFIER_ENABLED", True)
    industry_classifier.reset_classifier_cache()

    return model_path
