"""Trọng số của điểm ngữ nghĩa và điểm kỹ năng trong điểm tổng.

Điểm tổng = trọng số ngữ nghĩa * điểm ngữ nghĩa + trọng số kỹ năng * điểm kỹ
năng, hai trọng số cộng lại bằng 1. Tỉ lệ mặc định là 60/40. Script
ml/learn_score_weights.py học tỉ lệ từ dữ liệu rồi ghi vào
backend/models/score_weights.json, module này đọc file đó.

Điểm ngữ nghĩa có phân bố khác nhau tùy mô hình embedding và cách chia đoạn,
nên trọng số học cho một cấu hình không dùng được cho cấu hình khác. Thiếu file,
file hỏng, file của cấu hình khác hoặc chưa dùng được mô hình embedding (cách
tính dự phòng TF-IDF) thì dùng tỉ lệ mặc định.
"""

import json
import threading

from app import config, industry_features


# Phải trùng với FORMAT_VERSION trong ml/learn_score_weights.py.
FORMAT_VERSION = 1

DEFAULT_SEMANTIC_WEIGHT = 0.6
DEFAULT_SKILL_WEIGHT = 0.4

_lock = threading.Lock()
_info: dict | None = None
_loaded = False


# Đọc file trọng số một lần cho cả vòng đời của tiến trình backend.
def load_info() -> dict | None:
    global _info, _loaded

    if _loaded:
        return _info

    with _lock:
        if _loaded:
            return _info

        _loaded = True
        _info = None

        if not config.SCORE_WEIGHTS_ENABLED or not config.SCORE_WEIGHTS_PATH.is_file():
            return None

        try:
            info = json.loads(config.SCORE_WEIGHTS_PATH.read_text(encoding="utf-8"))
            semantic = float(info["semantic_weight"])
            skill = float(info["skill_weight"])
        except Exception:
            return None

        valid = (
            info.get("format_version") == FORMAT_VERSION
            and 0.0 <= semantic <= 1.0
            and 0.0 <= skill <= 1.0
            and abs(semantic + skill - 1.0) < 1e-6
        )

        if valid:
            _info = info

        return _info


# Xóa bộ nhớ đệm, dùng trong kiểm thử để đổi cấu hình.
def reset_cache() -> None:
    global _info, _loaded

    with _lock:
        _info = None
        _loaded = False


# (trọng số ngữ nghĩa, trọng số kỹ năng) đang dùng.
def get_weights() -> tuple[float, float]:
    info = load_info()

    if info is None:
        return DEFAULT_SEMANTIC_WEIGHT, DEFAULT_SKILL_WEIGHT

    model_name = industry_features.get_chunked_model_name()

    if model_name is None or info.get("embedding_model") != model_name:
        return DEFAULT_SEMANTIC_WEIGHT, DEFAULT_SKILL_WEIGHT

    return float(info["semantic_weight"]), float(info["skill_weight"])
