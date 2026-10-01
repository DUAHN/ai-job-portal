"""Kiểm thử phần huấn luyện và đánh giá mô hình phân loại nhóm ngành.

Không tải mô hình Sentence Transformers: hàm sinh vector được thay bằng một
hàm giả, biến mỗi từ thành một vị trí trong vector. Dữ liệu là CV giả được
tạo ngay trong test, mọi file được ghi vào thư mục tạm của pytest.
"""

import hashlib
import json
import math
import random

import joblib
import pytest

from app import embedding, industry_features
from app.industry_labels import INDUSTRY_LABELS
from ml import dataset, report, train, training


FAKE_MODEL_NAME = "fake-embedding-model"
FAKE_DIMENSION = 64

# Mỗi ngành giả có bộ từ vựng riêng, cộng thêm các từ chung ngành nào cũng có.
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


@pytest.fixture()
def fake_encoder(monkeypatch):
    calls: list[int] = []

    def encode(texts: list[str]) -> list[list[float]]:
        calls.append(len(texts))
        return [fake_vector(text) for text in texts]

    monkeypatch.setattr(embedding, "encode_texts", encode)
    monkeypatch.setattr(embedding, "get_model_name", lambda: FAKE_MODEL_NAME)
    monkeypatch.setattr(training, "N_JOBS", 1)

    return calls


# Tạo CV giả cho các ngành trong VOCABULARY.
def make_records(per_label: int, seed: int, prefix: str) -> list[dict[str, str]]:
    generator = random.Random(seed)
    records = []

    for label, words in VOCABULARY.items():
        for index in range(per_label):
            text = " ".join(
                generator.choice(words + COMMON_WORDS) for _ in range(60)
            )
            records.append({
                "id": f"{prefix}-{label}-{index}",
                "label": label,
                "text": text,
            })

    return records


def features_for(config, records):
    texts = [record["text"] for record in records]

    if config.feature == training.FEATURE_TEXT:
        return texts

    import numpy as np

    return np.asarray(industry_features.embed_documents(texts))


def labels_of(records):
    return [record["label"] for record in records]


# ---- Chia đoạn và sinh vector ----

def test_split_into_chunks():
    text = " ".join(f"w{index}" for index in range(200))

    chunks = industry_features.split_into_chunks(text, words_per_chunk=80)

    assert [len(chunk.split()) for chunk in chunks] == [80, 80, 40]
    assert chunks[0].startswith("w0 ")


def test_split_into_chunks_limits_count_and_handles_empty():
    text = " ".join(["word"] * 2000)

    assert len(industry_features.split_into_chunks(text)) == (
        industry_features.MAX_CHUNKS
    )
    assert industry_features.split_into_chunks("") == []
    assert industry_features.split_into_chunks(None) == []


def test_average_vectors_is_normalized():
    result = industry_features.average_vectors([[1.0, 0.0], [0.0, 1.0]])

    assert result == pytest.approx([math.sqrt(0.5), math.sqrt(0.5)])
    assert industry_features.average_vectors([[0.0, 0.0]]) == [0.0, 0.0]


def test_embed_documents_keeps_order_and_encodes_in_one_call(fake_encoder):
    long_text = " ".join(["python"] * 200)

    vectors = industry_features.embed_documents(["bep monan", long_text, ""])

    assert len(vectors) == 3
    assert vectors[0] == pytest.approx(fake_vector("bep monan"))
    assert vectors[1] == pytest.approx(fake_vector("python"))
    # Ba CV có 1 + 3 + 1 đoạn, tất cả được gửi trong một lần gọi mô hình.
    assert fake_encoder == [5]


def test_embed_documents_returns_none_when_model_fails(monkeypatch):
    monkeypatch.setattr(embedding, "encode_texts", lambda texts: [])

    assert industry_features.embed_documents(["some text"]) is None
    assert industry_features.embed_documents([]) == []


def test_embedding_model_name_is_none_in_fallback_mode():
    # Kiểm thử chạy với MATCH_USE_EMBEDDING_MODEL=0 nên chỉ có cách dự phòng.
    embedding.reset_model_cache()

    try:
        assert industry_features.get_embedding_model_name() is None
    finally:
        embedding.reset_model_cache()


# ---- Huấn luyện và đánh giá ----

def test_choose_fold_count():
    assert training.choose_fold_count(["A"] * 20 + ["B"] * 20) == 5
    assert training.choose_fold_count(["A"] * 20 + ["B"] * 3) == 3
    assert training.choose_fold_count(["A"] * 20 + ["B"] * 1) == 2


def test_top_k_accuracy():
    probabilities = [[0.6, 0.3, 0.1], [0.2, 0.3, 0.5], [0.1, 0.2, 0.7]]
    classes = ["A", "B", "C"]
    truth = ["A", "B", "A"]

    assert training.top_k_accuracy(probabilities, classes, truth, 1) == (
        pytest.approx(1 / 3)
    )
    assert training.top_k_accuracy(probabilities, classes, truth, 2) == (
        pytest.approx(2 / 3)
    )
    assert training.top_k_accuracy([], classes, [], 2) == 0.0


def test_group_top_k_accuracy_counts_labels_of_same_group_as_correct():
    # Java và .NET cùng nhóm "it"; Database thuộc nhóm "data".
    classes = ["JAVA-DEVELOPER", "DOTNET-DEVELOPER", "DATABASE", "FINANCE"]
    probabilities = [
        [0.1, 0.6, 0.2, 0.1],  # đoán .NET, thật là Java: đúng nhóm
        [0.1, 0.2, 0.6, 0.1],  # đoán Database, thật là Java: sai nhóm
        [0.4, 0.1, 0.3, 0.2],  # top-2 là Java và Database, thật là Finance
    ]
    truth = ["JAVA-DEVELOPER", "JAVA-DEVELOPER", "FINANCE"]

    assert training.group_top_k_accuracy(probabilities, classes, truth, 1) == (
        pytest.approx(1 / 3)
    )
    assert training.group_top_k_accuracy(probabilities, classes, truth, 2) == (
        pytest.approx(2 / 3)
    )
    assert training.group_top_k_accuracy([], classes, [], 2) == 0.0


@pytest.mark.parametrize("config", training.CONFIGS, ids=lambda c: c.name)
def test_each_config_learns_and_evaluates(config, fake_encoder):
    train_records = make_records(per_label=15, seed=1, prefix="train")
    test_records = make_records(per_label=5, seed=2, prefix="test")
    all_labels = list(INDUSTRY_LABELS)

    model = training.train_config(
        config,
        features_for(config, train_records),
        labels_of(train_records),
        c_values=[1.0],
    )
    result = training.evaluate(
        model,
        features_for(config, test_records),
        labels_of(test_records),
        all_labels,
    )

    assert model.best_c == 1.0
    assert 0.0 <= model.cv_macro_f1 <= 1.0
    assert result.count == 15
    assert result.accuracy >= 0.9
    assert result.top2_accuracy >= result.accuracy
    # Ma trận luôn đủ 43 ngành, kể cả ngành không có trong tập kiểm thử.
    assert len(result.confusion) == 43
    assert all(len(row) == 43 for row in result.confusion)
    assert sum(map(sum, result.confusion)) == 15
    assert set(result.per_label) == set(all_labels)
    assert result.per_label["SALES"]["support"] == 0


def test_evaluate_lists_mistakes(fake_encoder):
    config = training.CONFIGS[0]
    records = make_records(per_label=10, seed=3, prefix="x")
    model = training.train_config(
        config,
        features_for(config, records),
        labels_of(records),
        c_values=[1.0],
    )

    # Gán nhãn sai có chủ đích cho một CV đầu bếp.
    wrong = [dict(records[10], label="ACCOUNTANT")]
    result = training.evaluate(
        model,
        features_for(config, wrong),
        ["ACCOUNTANT"],
        list(INDUSTRY_LABELS),
    )

    assert result.accuracy == 0.0
    assert result.mistakes == [("ACCOUNTANT", "FOOD-AND-BEVERAGES", 1)]


def fake_trained(name: str, cv_score: float) -> training.TrainedModel:
    config = next(config for config in training.CONFIGS if config.name == name)

    return training.TrainedModel(
        config=config,
        pipeline=None,
        best_c=1.0,
        cv_macro_f1=cv_score,
        fit_seconds=1.0,
    )


def test_select_deployed_only_picks_embedding_configs():
    models = [
        fake_trained("tfidf-logreg", 0.95),
        fake_trained("embedding-logreg", 0.70),
        fake_trained("embedding-svm", 0.75),
    ]

    assert training.select_deployed(models).config.name == "embedding-svm"
    assert training.select_deployed(models[:1]) is None
    assert training.select_deployed([]) is None


# ---- Tài liệu kết quả ----

def test_every_label_has_abbreviation():
    assert set(report.LABEL_ABBREVIATIONS) == set(INDUSTRY_LABELS)
    assert len(set(report.LABEL_ABBREVIATIONS.values())) == 43


# ---- Script huấn luyện ----

def point_paths_to(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(dataset, "TRAIN_FILE", tmp_path / "processed" / "train.csv")
    monkeypatch.setattr(dataset, "TEST_FILE", tmp_path / "processed" / "test.csv")
    monkeypatch.setattr(
        dataset,
        "SUMMARY_FILE",
        tmp_path / "processed" / "dataset_summary.json",
    )
    monkeypatch.setattr(dataset, "VI_TEST_FILE", tmp_path / "private" / "vi.csv")
    monkeypatch.setattr(train, "TRAIN_CACHE", tmp_path / "processed" / "e-train.npz")
    monkeypatch.setattr(train, "TEST_CACHE", tmp_path / "processed" / "e-test.npz")
    monkeypatch.setattr(train, "VI_CACHE", tmp_path / "private" / "e-vi.npz")
    monkeypatch.setattr(train, "MODELS_DIR", tmp_path / "models")
    monkeypatch.setattr(
        train,
        "MODEL_FILE",
        tmp_path / "models" / "industry_classifier.joblib",
    )
    monkeypatch.setattr(
        train,
        "MODEL_INFO_FILE",
        tmp_path / "models" / "industry_classifier.json",
    )
    monkeypatch.setattr(train, "REPORT_FILE", tmp_path / "docs" / "results.md")
    monkeypatch.setattr(train, "CONFUSION_FILE", tmp_path / "docs" / "confusion.csv")
    monkeypatch.setattr(training, "C_VALUES", [1.0])


def write_datasets(with_vi: bool = True) -> list[dict[str, str]]:
    dataset.write_records(
        dataset.TRAIN_FILE,
        make_records(per_label=15, seed=1, prefix="train"),
    )
    dataset.write_records(
        dataset.TEST_FILE,
        make_records(per_label=5, seed=2, prefix="test"),
    )
    dataset.SUMMARY_FILE.write_text(
        json.dumps({
            "cleaning": {"total": 60, "kept": 60},
            "train": {"count": 45},
            "test": {"count": 15},
            "vietnamese_test": {"count": 6 if with_vi else 0},
        }),
        encoding="utf-8",
    )

    vi_records = make_records(per_label=2, seed=9, prefix="vi")

    if with_vi:
        dataset.write_records(dataset.VI_TEST_FILE, vi_records)

    return vi_records


def test_train_script_without_data(tmp_path, monkeypatch, capsys):
    point_paths_to(tmp_path, monkeypatch)

    assert train.main() == 1
    assert "ml.prepare_data" in capsys.readouterr().out


def test_train_script_saves_model_and_report(
    tmp_path,
    monkeypatch,
    capsys,
    fake_encoder,
):
    point_paths_to(tmp_path, monkeypatch)
    vi_records = write_datasets()

    assert train.main() == 0

    # Mô hình lưu được và dự đoán lại được từ vector.
    saved = joblib.load(train.MODEL_FILE)
    info = saved["info"]
    assert info["config"] in {"embedding-logreg", "embedding-svm"}
    assert info["embedding_model"] == FAKE_MODEL_NAME
    assert info["format_version"] == train.MODEL_FORMAT_VERSION
    assert info["words_per_chunk"] == industry_features.WORDS_PER_CHUNK
    assert sorted(info["labels"]) == sorted(VOCABULARY)
    assert info["vi_accuracy"] is not None

    vectors = industry_features.embed_documents(
        [record["text"] for record in vi_records]
    )
    predicted = list(saved["pipeline"].predict(vectors))
    assert predicted == [record["label"] for record in vi_records]

    info_file = json.loads(train.MODEL_INFO_FILE.read_text(encoding="utf-8"))
    assert info_file["config"] == info["config"]

    # Tài liệu kết quả có đủ bốn cấu hình và không chứa nội dung CV.
    markdown = train.REPORT_FILE.read_text(encoding="utf-8")
    for config in training.CONFIGS:
        assert config.description in markdown
    assert "(chọn)" in markdown
    assert "Kết quả trên CV tiếng Việt" in markdown
    assert "Ngưỡng độ tin cậy" in markdown
    assert vi_records[0]["text"][:30] not in markdown

    confusion_lines = train.CONFUSION_FILE.read_text(
        encoding="utf-8-sig"
    ).splitlines()
    assert len(confusion_lines) == 44

    # Lần chạy thứ hai dùng lại vector đã lưu, không gọi lại mô hình.
    capsys.readouterr()
    calls_before = len(fake_encoder)
    assert train.main() == 0
    assert "dùng lại vector đã lưu" in capsys.readouterr().out
    assert len(fake_encoder) == calls_before


def test_train_script_without_embedding_model(tmp_path, monkeypatch):
    point_paths_to(tmp_path, monkeypatch)
    monkeypatch.setattr(training, "N_JOBS", 1)
    write_datasets(with_vi=False)

    # Chế độ kiểm thử không có mô hình embedding, chỉ chạy được TF-IDF.
    embedding.reset_model_cache()

    try:
        assert train.main() == 0
    finally:
        embedding.reset_model_cache()

    assert not train.MODEL_FILE.exists()

    markdown = train.REPORT_FILE.read_text(encoding="utf-8")
    assert "TF-IDF + Logistic Regression" in markdown
    assert "Embedding + Logistic Regression" not in markdown
    assert "Chưa chọn được mô hình" in markdown


def test_confidence_table():
    probabilities = [[0.9, 0.1], [0.55, 0.45], [0.4, 0.6]]
    classes = ["A", "B"]
    truth = ["A", "B", "B"]

    rows = training.confidence_table(
        probabilities,
        classes,
        truth,
        thresholds=[0.0, 0.58, 0.95],
    )

    assert rows[0]["coverage"] == pytest.approx(1.0)
    assert rows[0]["top1_accuracy"] == pytest.approx(2 / 3)
    assert rows[0]["top2_accuracy"] == pytest.approx(1.0)
    # Ngưỡng 0.58: chỉ còn CV thứ nhất và thứ ba, cả hai đều đúng.
    assert rows[1]["count"] == 2
    assert rows[1]["top1_accuracy"] == pytest.approx(1.0)
    # Ngưỡng quá cao: không còn CV nào.
    assert rows[2]["count"] == 0
    assert rows[2]["coverage"] == 0.0
    assert rows[2]["top1_accuracy"] == 0.0
    assert training.confidence_table([], classes, []) == []
