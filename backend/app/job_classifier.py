"""Dự đoán nhóm nghề của tin tuyển dụng bằng mô hình học từ bộ VietJobs.

File mô hình do script ml/train_job_classifier.py tạo ra. Mô hình đoán một
trong 16 nhóm nghề (app/job_domains.py), không phải 43 nhãn của CV; bộ lọc
(app/industry_filter.py) đổi nhóm nghề sang ngành CV qua bảng ánh xạ.

Mô hình dùng chung mô hình embedding và cách chia đoạn với mô hình ngành của
CV (app/industry_features.py). Nếu không dùng được vì bất kỳ lý do gì (chưa có
file, file hỏng, khác mô hình embedding), module trả về None và bộ lọc quay về
dùng mô hình ngành của CV như trước.
"""

import threading

from app import config, industry_classifier, industry_features


# Phải trùng với MODEL_FORMAT_VERSION trong ml/train_job_classifier.py.
MODEL_FORMAT_VERSION = 1

# Tiền tố tên mô hình, lưu vào job_classifications.model_name. Nhờ tiền tố này
# hệ thống biết nhãn đã lưu là nhóm nghề hay ngành CV.
MODEL_NAME_PREFIX = "job-"

# Bộ lọc chỉ so hai nhóm nghề cao nhất của tin, lưu thêm một nhóm để tham khảo.
JOB_TOP_LABEL_COUNT = 3

_lock = threading.Lock()
_classifier: industry_classifier.LoadedClassifier | None = None
_loaded = False


# Kiểm tra file mô hình có dùng được với cấu hình hiện tại không.
def is_compatible(info: dict) -> bool:
    if info.get("format_version") != MODEL_FORMAT_VERSION:
        return False

    if info.get("embedding_model") != industry_features.get_embedding_model_name():
        return False

    return (
        info.get("words_per_chunk") == industry_features.WORDS_PER_CHUNK
        and info.get("max_chunks") == industry_features.MAX_CHUNKS
    )


# Nạp mô hình từ file, trả về None nếu không dùng được.
# Chỉ thử nạp một lần cho cả vòng đời của tiến trình backend.
def load_classifier() -> industry_classifier.LoadedClassifier | None:
    global _classifier, _loaded

    if _loaded:
        return _classifier

    with _lock:
        if _loaded:
            return _classifier

        _loaded = True
        _classifier = None

        if not config.JOB_CLASSIFIER_ENABLED or not config.JOB_MODEL_PATH.is_file():
            return None

        try:
            import joblib

            saved = joblib.load(config.JOB_MODEL_PATH)
            info = dict(saved["info"])
            pipeline = saved["pipeline"]
        except Exception:
            return None

        if not is_compatible(info):
            return None

        _classifier = industry_classifier.LoadedClassifier(
            pipeline=pipeline,
            info=info,
            name=f"{MODEL_NAME_PREFIX}{info.get('config', 'unknown')}-v{MODEL_FORMAT_VERSION}",
        )

        return _classifier


# Xóa mô hình khỏi bộ nhớ đệm. Dùng trong kiểm thử để đổi cấu hình.
def reset_classifier_cache() -> None:
    global _classifier, _loaded

    with _lock:
        _classifier = None
        _loaded = False


def is_available() -> bool:
    return load_classifier() is not None


# Tên mô hình đã lưu có phải của mô hình nhóm nghề không.
def is_job_model_name(model_name: str | None) -> bool:
    return bool(model_name and model_name.startswith(MODEL_NAME_PREFIX))


# Đoán nhóm nghề cho nhiều tin cùng lúc. Kết quả cùng dạng với
# industry_classifier.classify_texts, nhưng nhãn là mã nhóm nghề.
def classify_texts(texts: list[str | None]) -> list[dict[str, object] | None]:
    results: list[dict[str, object] | None] = [None] * len(texts)
    classifier = load_classifier()

    if classifier is None:
        return results

    positions = [
        index
        for index, text in enumerate(texts)
        if industry_classifier.has_enough_text(text)
    ]

    if not positions:
        return results

    vectors = industry_features.embed_documents([texts[index] for index in positions])

    if vectors is None:
        return results

    for index, result in zip(positions, classify_vectors(vectors)):
        results[index] = result

    return results


# Đoán nhóm nghề từ vector đã có sẵn (xem industry_classifier.classify_vectors).
# Tin dùng chung vector lưu trong job_embeddings với việc chấm điểm.
def classify_vectors(vectors) -> list[dict[str, object] | None]:
    classifier = load_classifier()

    if classifier is None or len(vectors) == 0:
        return [None] * len(vectors)

    try:
        probabilities = classifier.pipeline.predict_proba(vectors)
        classes = [str(label) for label in classifier.pipeline.classes_]
    except Exception:
        return [None] * len(vectors)

    return [
        industry_classifier.build_result(
            row,
            classes,
            classifier.name,
            JOB_TOP_LABEL_COUNT,
        )
        for row in probabilities
    ]
