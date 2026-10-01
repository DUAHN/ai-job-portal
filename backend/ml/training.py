"""Các cấu hình mô hình, huấn luyện và tính chỉ số đánh giá.

Bốn cấu hình được so sánh:

  tfidf-logreg        TF-IDF trên từ và cặp từ + Logistic Regression
  tfidf-svm           TF-IDF trên từ và cặp từ + SVM tuyến tính
  embedding-logreg    vector Sentence Transformers + Logistic Regression
  embedding-svm       vector Sentence Transformers + SVM tuyến tính

Hệ số C của mỗi cấu hình được chọn bằng kiểm định chéo 5 phần trên tập
huấn luyện, theo chỉ số macro F1. Tập kiểm thử chỉ dùng để báo cáo kết quả.

Chỉ hai cấu hình embedding được phép đưa vào hệ thống, vì mô hình đa ngôn ngữ
mới đọc được CV tiếng Việt. Hai cấu hình TF-IDF là mốc để so sánh.
"""

import time
from collections import Counter
from dataclasses import dataclass, field

import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    precision_recall_fscore_support,
)
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

from app.industry_labels import group_of


RANDOM_SEED = 42
CV_FOLDS = 5
C_VALUES = [0.1, 1.0, 10.0, 100.0]

# Số tiến trình chạy song song khi tìm C, -1 là dùng hết số nhân CPU.
N_JOBS = -1

FEATURE_TEXT = "text"
FEATURE_EMBEDDING = "embedding"


@dataclass
class ModelConfig:
    name: str
    description: str
    feature: str
    deployable: bool


CONFIGS: list[ModelConfig] = [
    ModelConfig(
        "tfidf-logreg",
        "TF-IDF + Logistic Regression",
        FEATURE_TEXT,
        deployable=False,
    ),
    ModelConfig(
        "tfidf-svm",
        "TF-IDF + SVM tuyến tính",
        FEATURE_TEXT,
        deployable=False,
    ),
    ModelConfig(
        "embedding-logreg",
        "Embedding + Logistic Regression",
        FEATURE_EMBEDDING,
        deployable=True,
    ),
    ModelConfig(
        "embedding-svm",
        "Embedding + SVM tuyến tính",
        FEATURE_EMBEDDING,
        deployable=True,
    ),
]


# Bộ phân loại dùng chung cho cả TF-IDF và embedding.
# SVM được bọc trong CalibratedClassifierCV để có xác suất, dùng làm độ tin
# cậy khi dự đoán và để tính độ chính xác top-2.
def build_classifier(config_name: str):
    if config_name.endswith("logreg"):
        return LogisticRegression(
            max_iter=3000,
            class_weight="balanced",
        )

    return CalibratedClassifierCV(
        estimator=LinearSVC(
            class_weight="balanced",
            dual="auto",
            max_iter=5000,
            random_state=RANDOM_SEED,
        ),
        cv=3,
    )


# Tên tham số C trong lưới tìm kiếm, khác nhau giữa hai loại bộ phân loại.
def c_param_name(config_name: str) -> str:
    if config_name.endswith("logreg"):
        return "classifier__C"

    return "classifier__estimator__C"


# Tạo pipeline hoàn chỉnh cho một cấu hình.
# Vector embedding đã được chuẩn hóa độ dài 1 nên đưa thẳng vào bộ phân loại.
def build_pipeline(config: ModelConfig) -> Pipeline:
    steps = []

    if config.feature == FEATURE_TEXT:
        steps.append((
            "tfidf",
            TfidfVectorizer(
                ngram_range=(1, 2),
                min_df=2,
                max_df=0.9,
                sublinear_tf=True,
                max_features=50_000,
            ),
        ))

    steps.append(("classifier", build_classifier(config.name)))

    return Pipeline(steps)


# Số phần kiểm định chéo, giảm xuống nếu có ngành quá ít mẫu.
def choose_fold_count(labels: list[str], wanted: int = CV_FOLDS) -> int:
    smallest = min(Counter(labels).values())

    return max(2, min(wanted, smallest))


@dataclass
class TrainedModel:
    config: ModelConfig
    pipeline: Pipeline
    best_c: float
    cv_macro_f1: float
    fit_seconds: float


# Huấn luyện một cấu hình: tìm C bằng kiểm định chéo rồi huấn luyện lại
# trên toàn bộ tập huấn luyện với C tốt nhất.
def train_config(
    config: ModelConfig,
    features,
    labels: list[str],
    c_values: list[float] | None = None,
    n_jobs: int | None = None,
) -> TrainedModel:
    folds = StratifiedKFold(
        n_splits=choose_fold_count(labels),
        shuffle=True,
        random_state=RANDOM_SEED,
    )

    search = GridSearchCV(
        build_pipeline(config),
        {c_param_name(config.name): c_values or C_VALUES},
        scoring="f1_macro",
        cv=folds,
        n_jobs=N_JOBS if n_jobs is None else n_jobs,
        refit=True,
    )

    started = time.perf_counter()
    search.fit(features, labels)
    elapsed = time.perf_counter() - started

    return TrainedModel(
        config=config,
        pipeline=search.best_estimator_,
        best_c=float(search.best_params_[c_param_name(config.name)]),
        cv_macro_f1=float(search.best_score_),
        fit_seconds=elapsed,
    )


# Tỉ lệ mẫu có nhãn đúng nằm trong k nhãn có xác suất cao nhất.
def top_k_accuracy(
    probabilities,
    classes: list[str],
    true_labels: list[str],
    k: int,
) -> float:
    if not true_labels:
        return 0.0

    top_indexes = np.argsort(-np.asarray(probabilities), axis=1)[:, :k]
    hits = sum(
        label in {classes[index] for index in row}
        for label, row in zip(true_labels, top_indexes)
    )

    return hits / len(true_labels)


# Tỉ lệ mẫu có nhóm cha của nhãn đúng nằm trong nhóm cha của k nhãn cao nhất.
# Với k = 2 đây chính là điều kiện bộ lọc tin tuyển dụng cần: nhầm Java thành
# .NET vẫn tính là đúng vì cùng nhóm Công nghệ thông tin.
def group_top_k_accuracy(
    probabilities,
    classes: list[str],
    true_labels: list[str],
    k: int,
) -> float:
    if not true_labels:
        return 0.0

    top_indexes = np.argsort(-np.asarray(probabilities), axis=1)[:, :k]
    hits = sum(
        group_of(label) in {group_of(classes[index]) for index in row}
        for label, row in zip(true_labels, top_indexes)
    )

    return hits / len(true_labels)


# Các ngưỡng độ tin cậy được thử khi phân tích nên lọc tin theo ngành lúc nào.
CONFIDENCE_THRESHOLDS = [0.0, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8]


# Với mỗi ngưỡng: bao nhiêu phần trăm CV có độ tin cậy cao nhất đạt ngưỡng,
# và trong nhóm CV đó mô hình đoán đúng bao nhiêu (top-1 và top-2).
def confidence_table(
    probabilities,
    classes: list[str],
    true_labels: list[str],
    thresholds: list[float] | None = None,
) -> list[dict[str, float]]:
    matrix = np.asarray(probabilities)
    rows = []

    if not true_labels:
        return rows

    confidences = matrix.max(axis=1)

    for threshold in thresholds or CONFIDENCE_THRESHOLDS:
        selected = [
            index
            for index, value in enumerate(confidences)
            if value >= threshold
        ]
        chosen_labels = [true_labels[index] for index in selected]
        chosen_probabilities = matrix[selected] if selected else []

        rows.append({
            "threshold": threshold,
            "coverage": len(selected) / len(true_labels),
            "count": len(selected),
            "top1_accuracy": top_k_accuracy(
                chosen_probabilities, classes, chosen_labels, 1
            ),
            "top2_accuracy": top_k_accuracy(
                chosen_probabilities, classes, chosen_labels, 2
            ),
        })

    return rows


@dataclass
class Evaluation:
    count: int
    accuracy: float
    macro_precision: float
    macro_recall: float
    macro_f1: float
    weighted_f1: float
    top2_accuracy: float
    group_accuracy: float = 0.0
    group_top2_accuracy: float = 0.0
    labels: list[str] = field(default_factory=list)
    per_label: dict[str, dict[str, float]] = field(default_factory=dict)
    confusion: list[list[int]] = field(default_factory=list)
    mistakes: list[tuple[str, str, int]] = field(default_factory=list)
    confidence: list[dict[str, float]] = field(default_factory=list)


# Đánh giá một mô hình đã huấn luyện trên một tập dữ liệu.
# labels là danh sách nhãn đầy đủ, để ma trận nhầm lẫn luôn đủ 43 hàng
# kể cả khi tập kiểm thử thiếu một vài ngành.
def evaluate(
    model: TrainedModel,
    features,
    true_labels: list[str],
    labels: list[str],
) -> Evaluation:
    predicted = list(model.pipeline.predict(features))
    probabilities = model.pipeline.predict_proba(features)
    classes = list(model.pipeline.classes_)

    # Chỉ tính chỉ số trung bình trên các ngành thật sự có trong tập này.
    present = sorted(set(true_labels))

    macro = precision_recall_fscore_support(
        true_labels,
        predicted,
        labels=present,
        average="macro",
        zero_division=0,
    )
    weighted = precision_recall_fscore_support(
        true_labels,
        predicted,
        labels=present,
        average="weighted",
        zero_division=0,
    )
    per_label_scores = precision_recall_fscore_support(
        true_labels,
        predicted,
        labels=labels,
        zero_division=0,
    )

    per_label = {
        label: {
            "precision": float(per_label_scores[0][index]),
            "recall": float(per_label_scores[1][index]),
            "f1": float(per_label_scores[2][index]),
            "support": int(per_label_scores[3][index]),
        }
        for index, label in enumerate(labels)
    }

    mistakes = Counter(
        (truth, guess)
        for truth, guess in zip(true_labels, predicted)
        if truth != guess
    )

    return Evaluation(
        count=len(true_labels),
        accuracy=float(accuracy_score(true_labels, predicted)),
        macro_precision=float(macro[0]),
        macro_recall=float(macro[1]),
        macro_f1=float(macro[2]),
        weighted_f1=float(weighted[2]),
        top2_accuracy=top_k_accuracy(probabilities, classes, true_labels, 2),
        group_accuracy=group_top_k_accuracy(probabilities, classes, true_labels, 1),
        group_top2_accuracy=group_top_k_accuracy(
            probabilities, classes, true_labels, 2
        ),
        labels=list(labels),
        per_label=per_label,
        confusion=confusion_matrix(
            true_labels,
            predicted,
            labels=labels,
        ).tolist(),
        mistakes=[
            (truth, guess, count)
            for (truth, guess), count in mistakes.most_common()
        ],
        confidence=confidence_table(probabilities, classes, true_labels),
    )


# Chọn mô hình đưa vào hệ thống: trong các cấu hình được phép, lấy cấu hình
# có macro F1 kiểm định chéo cao nhất. Không chọn theo tập kiểm thử để kết
# quả báo cáo không bị thiên lệch.
def select_deployed(models: list[TrainedModel]) -> TrainedModel | None:
    candidates = [model for model in models if model.config.deployable]

    if not candidates:
        return None

    return max(candidates, key=lambda model: model.cv_macro_f1)
