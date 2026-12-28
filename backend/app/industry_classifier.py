"""Dự đoán nhóm ngành của CV bằng mô hình đã huấn luyện.

File mô hình do script ml/train.py tạo ra. Module này chỉ đọc file đó, không
huấn luyện gì. Mô hình được nạp một lần rồi giữ trong bộ nhớ.

Nếu không dùng được mô hình vì bất kỳ lý do gì (chưa có file, file hỏng, file
của phiên bản khác, hoặc mô hình Sentence Transformers không chạy), module
trả về None thay vì báo lỗi. Bên gọi hiểu là chưa phân loại được, còn các
chức năng khác của hệ thống vẫn chạy bình thường.
"""

import threading
from dataclasses import dataclass

from app import config, industry_features
from app.industry_text import clean_classifier_text, count_words


# Phải trùng với MODEL_FORMAT_VERSION trong ml/train.py.
MODEL_FORMAT_VERSION = 1

# CV ít chữ hơn mức này không đủ nội dung để đoán ngành.
MIN_WORDS = 20

# Số ngành có xác suất cao nhất được lưu kèm kết quả. Bộ lọc theo xác suất cộng
# dồn (app/industry_filter.py) cần tới INDUSTRY_FILTER_MAX_LABELS ngành.
TOP_LABEL_COUNT = 5

# Số ngành hiển thị cho người dùng, ít hơn số được lưu.
DISPLAY_LABEL_COUNT = 3


@dataclass
class LoadedClassifier:
    pipeline: object
    info: dict
    name: str


_lock = threading.Lock()
_classifier: LoadedClassifier | None = None
_loaded = False


# Kiểm tra file mô hình có dùng được với cấu hình hiện tại không.
def is_compatible(info: dict, format_version: int = MODEL_FORMAT_VERSION) -> bool:
    if info.get("format_version") != format_version:
        return False

    # Vector lúc dự đoán phải do đúng mô hình embedding và đúng cách chia
    # đoạn như lúc huấn luyện, nếu không kết quả sẽ sai mà không báo lỗi.
    if info.get("embedding_model") != industry_features.get_embedding_model_name():
        return False

    return (
        info.get("words_per_chunk") == industry_features.WORDS_PER_CHUNK
        and info.get("max_chunks") == industry_features.MAX_CHUNKS
    )


# Đọc một file mô hình, trả về None nếu không dùng được. job_classifier cũng
# dùng hàm này, khác nhau ở phiên bản định dạng và tiền tố tên mô hình.
def read_model_file(
    path,
    format_version: int,
    name_prefix: str = "",
) -> LoadedClassifier | None:
    if not path.is_file():
        return None

    try:
        import joblib

        saved = joblib.load(path)
        info = dict(saved["info"])
        pipeline = saved["pipeline"]
    except Exception:
        return None

    if not is_compatible(info, format_version):
        return None

    return LoadedClassifier(
        pipeline=pipeline,
        info=info,
        name=f"{name_prefix}{info.get('config', 'unknown')}-v{format_version}",
    )


# Nạp mô hình từ file, trả về None nếu không dùng được.
# Chỉ thử nạp một lần cho cả vòng đời của tiến trình backend.
def load_classifier() -> LoadedClassifier | None:
    global _classifier, _loaded

    if _loaded:
        return _classifier

    with _lock:
        if _loaded:
            return _classifier

        _loaded = True
        _classifier = None

        if config.INDUSTRY_CLASSIFIER_ENABLED:
            _classifier = read_model_file(
                config.INDUSTRY_MODEL_PATH,
                MODEL_FORMAT_VERSION,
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


# CV có đủ chữ để phân loại hay không.
def has_enough_text(text: str | None) -> bool:
    return count_words(clean_classifier_text(text)) >= MIN_WORDS


# Chuyển một hàng xác suất thành kết quả gồm ngành, độ tin cậy và top ngành.
def build_result(
    probabilities,
    classes: list[str],
    model_name: str,
    top_count: int = TOP_LABEL_COUNT,
) -> dict[str, object]:
    ranked = sorted(
        zip(classes, probabilities),
        key=lambda item: float(item[1]),
        reverse=True,
    )[:top_count]

    top_labels = [
        {"label": str(label), "confidence": round(float(value), 4)}
        for label, value in ranked
    ]

    return {
        "label": top_labels[0]["label"],
        "confidence": top_labels[0]["confidence"],
        "top_labels": top_labels,
        "model_name": model_name,
    }


# Phân loại các văn bản đủ chữ bằng hàm classify (nhận vector, trả kết quả).
# Kết quả cùng thứ tự với đầu vào; văn bản nào không phân loại được thì ở vị
# trí đó là None.
def classify_long_texts(
    texts: list[str | None],
    classify,
) -> list[dict[str, object] | None]:
    results: list[dict[str, object] | None] = [None] * len(texts)
    positions = [
        index for index, text in enumerate(texts) if has_enough_text(text)
    ]

    if not positions:
        return results

    vectors = industry_features.embed_documents(
        [texts[index] for index in positions]
    )

    if vectors is None:
        return results

    for index, result in zip(positions, classify(vectors)):
        results[index] = result

    return results


# Phân loại nhiều văn bản cùng lúc, xem classify_long_texts.
def classify_texts(texts: list[str | None]) -> list[dict[str, object] | None]:
    # Chưa có mô hình thì khỏi sinh vector.
    if load_classifier() is None:
        return [None] * len(texts)

    return classify_long_texts(texts, classify_vectors)


# Chạy một mô hình đã nạp trên các vector. Toàn None nếu không có mô hình hoặc
# mô hình lỗi.
def predict_vectors(
    classifier: LoadedClassifier | None,
    vectors,
    top_count: int = TOP_LABEL_COUNT,
) -> list[dict[str, object] | None]:
    if classifier is None or len(vectors) == 0:
        return [None] * len(vectors)

    try:
        probabilities = classifier.pipeline.predict_proba(vectors)
        classes = [str(label) for label in classifier.pipeline.classes_]
    except Exception:
        return [None] * len(vectors)

    return [
        build_result(row, classes, classifier.name, top_count)
        for row in probabilities
    ]


# Phân loại từ vector đã có sẵn (cùng cách sinh vector như industry_features).
# Dùng khi vector đã được tính cho mục đích khác, ví dụ vector lưu của tin tuyển
# dụng, để khỏi sinh lại. Kết quả cùng thứ tự với vectors.
def classify_vectors(vectors) -> list[dict[str, object] | None]:
    return predict_vectors(load_classifier(), vectors)


# Phân loại một văn bản CV.
def classify_text(text: str | None) -> dict[str, object] | None:
    return classify_texts([text])[0]
