"""Biến văn bản thành vector và đo độ tương đồng giữa các văn bản.

Module này là lớp nền cho việc so khớp ngữ nghĩa giữa CV và tin tuyển
dụng. Nó chỉ làm việc với chuỗi văn bản, không đụng tới database.

Có hai cách tính:

  sentence-transformers  dùng mô hình đa ngôn ngữ chạy offline trên máy,
                         hiểu được ý nghĩa của câu chứ không chỉ từ khóa
  tfidf-cosine-v1        cách dự phòng thuần Python, chỉ so trùng từ,
                         dùng khi máy chưa cài được thư viện mô hình

Mô hình được nạp một lần rồi giữ lại trong bộ nhớ. Nếu không nạp được vì
bất kỳ lý do gì, module tự chuyển sang cách dự phòng thay vì báo lỗi ra
ngoài, để hệ thống vẫn chấm được điểm.

Tên cách tính đang dùng được lưu vào cột model_name của bảng job_matches.
"""

import math
import re
import threading
import unicodedata
from collections import Counter

from app import config


# Tên cách tính dự phòng, lưu kèm kết quả so khớp.
FALLBACK_MODEL_NAME = "tfidf-cosine-v1"

# Văn bản dài hơn mức này được cắt bớt trước khi đưa vào mô hình,
# vì phần đuôi của một CV rất dài hầu như không đổi kết quả.
MAX_INPUT_LENGTH = 20_000

# Chỉ giữ chữ và số khi tách từ cho cách dự phòng.
WORD_PATTERN = re.compile(r"[a-z0-9+#.]+")

# Khóa để hai request cùng lúc không nạp mô hình hai lần.
_model_lock = threading.Lock()

# Bộ nhớ đệm của mô hình đã nạp. None nghĩa là chưa thử nạp lần nào.
_model = None
_model_name: str | None = None
_model_loaded = False


# Bỏ dấu tiếng Việt và đưa về chữ thường, dùng cho cách dự phòng.
def normalize_text(text: str) -> str:
    lowered = text.lower().replace("đ", "d")
    decomposed = unicodedata.normalize("NFD", lowered)

    return "".join(
        character
        for character in decomposed
        if not unicodedata.combining(character)
    )


# Cắt bớt văn bản quá dài và bỏ khoảng trắng thừa.
def clean_input(text: str | None) -> str:
    if not text:
        return ""

    return re.sub(r"\s+", " ", text).strip()[:MAX_INPUT_LENGTH]


# Nạp mô hình Sentence Transformers, trả về None nếu không nạp được.
# Chỉ thử nạp đúng một lần cho cả vòng đời của tiến trình backend.
def load_model():
    global _model, _model_name, _model_loaded

    if _model_loaded:
        return _model

    with _model_lock:
        if _model_loaded:
            return _model

        _model_loaded = True

        if not config.MATCH_USE_EMBEDDING_MODEL:
            return None

        try:
            from sentence_transformers import SentenceTransformer

            _model = SentenceTransformer(config.MATCH_EMBEDDING_MODEL)
            _model_name = config.MATCH_EMBEDDING_MODEL
        except Exception:
            # Chưa cài được thư viện, chưa tải được mô hình, hoặc máy
            # không đủ bộ nhớ: dùng cách dự phòng, không dừng hệ thống.
            _model = None
            _model_name = None

        return _model


# Tên cách tính đang thực sự được dùng, để lưu vào model_name.
def get_model_name() -> str:
    load_model()

    return _model_name or FALLBACK_MODEL_NAME


# Xóa mô hình khỏi bộ nhớ đệm. Dùng trong kiểm thử để đổi cấu hình.
def reset_model_cache() -> None:
    global _model, _model_name, _model_loaded

    with _model_lock:
        _model = None
        _model_name = None
        _model_loaded = False


# Tách văn bản thành danh sách từ cho cách dự phòng.
def tokenize(text: str) -> list[str]:
    return WORD_PATTERN.findall(normalize_text(text))


# Tính trọng số TF-IDF cho một văn bản trong nhóm văn bản đang xét.
def build_tfidf_vector(
    tokens: list[str],
    document_frequency: Counter,
    document_count: int,
) -> dict[str, float]:
    if not tokens:
        return {}

    counts = Counter(tokens)
    vector: dict[str, float] = {}

    for word, count in counts.items():
        # Từ xuất hiện ở mọi văn bản thì gần như không phân biệt được gì,
        # nên trọng số của nó thấp đi.
        inverse = math.log(
            (document_count + 1) / (document_frequency[word] + 1)
        ) + 1.0
        vector[word] = (count / len(tokens)) * inverse

    return vector


# Cosine giữa hai vector dạng từ điển, kết quả nằm trong khoảng 0 đến 1.
def cosine_of_vectors(
    first: dict[str, float],
    second: dict[str, float],
) -> float:
    if not first or not second:
        return 0.0

    # Duyệt theo vector ngắn hơn cho nhanh.
    if len(second) < len(first):
        first, second = second, first

    product = sum(
        value * second.get(word, 0.0) for word, value in first.items()
    )

    if product <= 0.0:
        return 0.0

    first_length = math.sqrt(sum(value * value for value in first.values()))
    second_length = math.sqrt(sum(value * value for value in second.values()))

    if first_length == 0.0 or second_length == 0.0:
        return 0.0

    return product / (first_length * second_length)


# Cách dự phòng: so độ trùng từ giữa một văn bản gốc và nhiều văn bản khác.
def fallback_similarity_scores(
    source: str,
    targets: list[str],
) -> list[float]:
    documents = [tokenize(source)] + [tokenize(target) for target in targets]
    document_count = len(documents)

    document_frequency: Counter = Counter()

    for tokens in documents:
        document_frequency.update(set(tokens))

    vectors = [
        build_tfidf_vector(tokens, document_frequency, document_count)
        for tokens in documents
    ]

    return [
        cosine_of_vectors(vectors[0], vector) for vector in vectors[1:]
    ]


# Cosine giữa hai vector số thực do mô hình sinh ra.
def cosine_of_lists(first: list[float], second: list[float]) -> float:
    product = sum(a * b for a, b in zip(first, second))

    first_length = math.sqrt(sum(a * a for a in first))
    second_length = math.sqrt(sum(b * b for b in second))

    if first_length == 0.0 or second_length == 0.0:
        return 0.0

    return product / (first_length * second_length)


# Sinh vector cho danh sách văn bản bằng mô hình đã nạp.
def encode_texts(texts: list[str]) -> list[list[float]]:
    model = load_model()

    if model is None:
        return []

    try:
        vectors = model.encode(texts, convert_to_numpy=False)
    except Exception:
        return []

    return [[float(value) for value in vector] for vector in vectors]


# Độ tương đồng giữa một văn bản gốc và nhiều văn bản khác.
# Kết quả là danh sách số trong khoảng 0 đến 1, cùng thứ tự với targets.
def similarity_scores(source: str | None, targets: list[str]) -> list[float]:
    cleaned_source = clean_input(source)
    cleaned_targets = [clean_input(target) for target in targets]

    if not cleaned_source or not cleaned_targets:
        return [0.0] * len(targets)

    vectors = encode_texts([cleaned_source] + cleaned_targets)

    if len(vectors) == len(cleaned_targets) + 1:
        scores = [
            cosine_of_lists(vectors[0], vector) for vector in vectors[1:]
        ]
    else:
        scores = fallback_similarity_scores(cleaned_source, cleaned_targets)

    # Văn bản rỗng luôn cho 0, và điểm luôn nằm trong khoảng 0 đến 1.
    return [
        0.0 if not target else min(1.0, max(0.0, score))
        for score, target in zip(scores, cleaned_targets)
    ]


# Độ tương đồng giữa đúng hai văn bản.
def similarity(source: str | None, target: str | None) -> float:
    return similarity_scores(source, [target or ""])[0]
