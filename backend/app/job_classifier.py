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

from app import config, industry_classifier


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

        if config.JOB_CLASSIFIER_ENABLED:
            _classifier = industry_classifier.read_model_file(
                config.JOB_MODEL_PATH,
                MODEL_FORMAT_VERSION,
                MODEL_NAME_PREFIX,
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
    if load_classifier() is None:
        return [None] * len(texts)

    return industry_classifier.classify_long_texts(texts, classify_vectors)


# Đoán nhóm nghề từ vector đã có sẵn (xem industry_classifier.classify_vectors).
# Tin dùng chung vector lưu trong job_embeddings với việc chấm điểm.
def classify_vectors(vectors) -> list[dict[str, object] | None]:
    return industry_classifier.predict_vectors(
        load_classifier(),
        vectors,
        JOB_TOP_LABEL_COUNT,
    )
