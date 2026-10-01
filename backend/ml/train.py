"""Huấn luyện, so sánh và lưu mô hình phân loại nhóm ngành.

Chạy từ thư mục backend, sau khi đã chạy ml.prepare_data:

    .venv\\Scripts\\python.exe -m ml.train

Kết quả:
  models/industry_classifier.joblib           mô hình đưa vào hệ thống
  models/industry_classifier.json             thông tin mô hình, đọc được
  docs/industry-classification-results.md     bảng kết quả cho báo cáo
  docs/industry-classification-confusion.csv  ma trận nhầm lẫn

Lần chạy đầu phải sinh vector cho khoảng 11 nghìn CV nên mất vài phút. Vector
được lưu lại trong data/, các lần chạy sau dùng lại nên nhanh hơn nhiều.
"""

import hashlib
import json
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import sklearn

from app import industry_features
from app.industry_labels import INDUSTRY_LABELS
from ml import dataset, report, training


BACKEND_DIR = dataset.BACKEND_DIR
PROJECT_DIR = BACKEND_DIR.parent

MODELS_DIR = BACKEND_DIR / "models"
MODEL_FILE = MODELS_DIR / "industry_classifier.joblib"
MODEL_INFO_FILE = MODELS_DIR / "industry_classifier.json"

REPORT_FILE = PROJECT_DIR / "docs" / "industry-classification-results.md"
CONFUSION_FILE = PROJECT_DIR / "docs" / "industry-classification-confusion.csv"

# Vector đã sinh được lưu lại. File của CV tiếng Việt nằm trong private/.
TRAIN_CACHE = dataset.PROCESSED_DIR / "embeddings-train.npz"
TEST_CACHE = dataset.PROCESSED_DIR / "embeddings-test.npz"
VI_CACHE = dataset.PRIVATE_DIR / "embeddings-vi.npz"

# Số CV sinh vector trong một lượt, để in được tiến độ.
EMBED_BATCH_SIZE = 64

# Tăng khi đổi cấu trúc file mô hình, để module dự đoán nhận ra file cũ.
MODEL_FORMAT_VERSION = 1


# Khóa nhận diện một bộ vector: đổi mô hình, cách chia đoạn hoặc dữ liệu
# thì khóa đổi theo và vector được sinh lại.
def cache_key(model_name: str, records: list[dict[str, str]]) -> str:
    digest = hashlib.sha256()
    digest.update(model_name.encode("utf-8"))
    digest.update(
        f"{industry_features.WORDS_PER_CHUNK}:"
        f"{industry_features.MAX_CHUNKS}".encode("utf-8")
    )

    for record in records:
        digest.update(record["id"].encode("utf-8"))
        digest.update(record["text"].encode("utf-8"))

    return digest.hexdigest()


# Sinh vector cho danh sách CV, có in tiến độ. Trả về None nếu thất bại.
def embed_records(
    records: list[dict[str, str]],
    title: str,
) -> np.ndarray | None:
    vectors: list[list[float]] = []

    for start in range(0, len(records), EMBED_BATCH_SIZE):
        batch = records[start:start + EMBED_BATCH_SIZE]
        batch_vectors = industry_features.embed_documents(
            [record["text"] for record in batch]
        )

        if batch_vectors is None:
            print()
            return None

        vectors.extend(batch_vectors)
        print(
            f"\r  {title}: {len(vectors)}/{len(records)} CV",
            end="",
            flush=True,
        )

    print()

    return np.asarray(vectors, dtype=np.float32)


# Đọc vector đã lưu nếu còn khớp, không thì sinh mới và lưu lại.
def load_or_embed(
    records: list[dict[str, str]],
    cache_path: Path,
    model_name: str,
    title: str,
) -> np.ndarray | None:
    key = cache_key(model_name, records)

    if cache_path.is_file():
        with np.load(cache_path, allow_pickle=False) as cached:
            if str(cached["key"]) == key:
                print(f"  {title}: dùng lại vector đã lưu")
                return cached["vectors"]

    vectors = embed_records(records, title)

    if vectors is not None:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        np.savez(cache_path, key=np.array(key), vectors=vectors)

    return vectors


def read_summary() -> dict:
    if not dataset.SUMMARY_FILE.is_file():
        return {}

    return json.loads(dataset.SUMMARY_FILE.read_text(encoding="utf-8"))


def labels_of(records: list[dict[str, str]]) -> list[str]:
    return [record["label"] for record in records]


def texts_of(records: list[dict[str, str]]) -> list[str]:
    return [record["text"] for record in records]


# Lưu mô hình được chọn cùng các thông tin cần để dự đoán lại đúng cách.
def save_model(
    model: training.TrainedModel,
    embedding_model: str,
    test_result: training.Evaluation,
    vi_result: training.Evaluation | None,
    environment: dict[str, str],
) -> None:
    info = {
        "format_version": MODEL_FORMAT_VERSION,
        "config": model.config.name,
        "description": model.config.description,
        "embedding_model": embedding_model,
        "words_per_chunk": industry_features.WORDS_PER_CHUNK,
        "max_chunks": industry_features.MAX_CHUNKS,
        "labels": [str(label) for label in model.pipeline.classes_],
        "best_c": model.best_c,
        "cv_macro_f1": round(model.cv_macro_f1, 4),
        "test_accuracy": round(test_result.accuracy, 4),
        "test_macro_f1": round(test_result.macro_f1, 4),
        "test_top2_accuracy": round(test_result.top2_accuracy, 4),
        "vi_accuracy": round(vi_result.accuracy, 4) if vi_result else None,
        "vi_top2_accuracy": (
            round(vi_result.top2_accuracy, 4) if vi_result else None
        ),
        **environment,
    }

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump({"info": info, "pipeline": model.pipeline}, MODEL_FILE)
    MODEL_INFO_FILE.write_text(
        json.dumps(info, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


# In bảng tóm tắt kết quả ra màn hình.
def print_summary(
    models: list[training.TrainedModel],
    test_results: dict[str, training.Evaluation],
    vi_results: dict[str, training.Evaluation],
) -> None:
    print(
        f"\n{'Cấu hình':<20}{'Acc':>8}{'MacroF1':>9}{'Top-2':>8}"
        f"{'Acc Việt':>10}{'Top-2 Việt':>12}"
    )

    for model in models:
        name = model.config.name
        test = test_results[name]
        vi = vi_results.get(name)

        print(
            f"{name:<20}"
            f"{test.accuracy:>8.3f}"
            f"{test.macro_f1:>9.3f}"
            f"{test.top2_accuracy:>8.3f}"
            f"{(f'{vi.accuracy:.3f}' if vi else '-'):>10}"
            f"{(f'{vi.top2_accuracy:.3f}' if vi else '-'):>12}"
        )


def main() -> int:
    if not dataset.TRAIN_FILE.is_file() or not dataset.TEST_FILE.is_file():
        print(
            "Chưa có data/processed/train.csv và test.csv.\n"
            "Hãy chạy trước: .venv\\Scripts\\python.exe -m ml.prepare_data"
        )
        return 1

    train = dataset.read_records(dataset.TRAIN_FILE)
    test = dataset.read_records(dataset.TEST_FILE)
    vi = (
        dataset.read_records(dataset.VI_TEST_FILE)
        if dataset.VI_TEST_FILE.is_file()
        else []
    )
    labels = list(INDUSTRY_LABELS)

    print(
        f"Tập huấn luyện {len(train)} CV, kiểm thử {len(test)} CV, "
        f"CV tiếng Việt {len(vi)} CV."
    )

    features = {
        training.FEATURE_TEXT: {
            "train": texts_of(train),
            "test": texts_of(test),
            "vi": texts_of(vi),
        },
    }

    print("\nĐang nạp mô hình embedding...")
    embedding_model = industry_features.get_embedding_model_name()

    if embedding_model is None:
        print(
            "  Không nạp được mô hình Sentence Transformers. Chỉ chạy các "
            "cấu hình TF-IDF và không lưu mô hình."
        )
    else:
        print(f"  {embedding_model}")
        train_vectors = load_or_embed(
            train, TRAIN_CACHE, embedding_model, "Tập huấn luyện"
        )
        test_vectors = load_or_embed(
            test, TEST_CACHE, embedding_model, "Tập kiểm thử"
        )
        vi_vectors = (
            load_or_embed(vi, VI_CACHE, embedding_model, "CV tiếng Việt")
            if vi
            else np.zeros((0, 1), dtype=np.float32)
        )

        if train_vectors is None or test_vectors is None or vi_vectors is None:
            print("  Sinh vector thất bại, bỏ qua các cấu hình embedding.")
            embedding_model = None
        else:
            features[training.FEATURE_EMBEDDING] = {
                "train": train_vectors,
                "test": test_vectors,
                "vi": vi_vectors,
            }

    models: list[training.TrainedModel] = []
    test_results: dict[str, training.Evaluation] = {}
    vi_results: dict[str, training.Evaluation] = {}

    for config in training.CONFIGS:
        if config.feature not in features:
            continue

        print(f"\nĐang huấn luyện {config.description} ...")
        feature_set = features[config.feature]

        model = training.train_config(
            config,
            feature_set["train"],
            labels_of(train),
            n_jobs=training.N_JOBS,
        )
        models.append(model)

        test_results[config.name] = training.evaluate(
            model,
            feature_set["test"],
            labels_of(test),
            labels,
        )

        if vi:
            vi_results[config.name] = training.evaluate(
                model,
                feature_set["vi"],
                labels_of(vi),
                labels,
            )

        print(
            f"  C={model.best_c:g}, macro F1 kiểm định chéo "
            f"{model.cv_macro_f1:.3f}, {model.fit_seconds:.0f} giây"
        )

    environment = {
        "trained_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "python": platform.python_version(),
        "sklearn": sklearn.__version__,
    }

    deployed = training.select_deployed(models)

    if deployed and embedding_model:
        save_model(
            deployed,
            embedding_model,
            test_results[deployed.config.name],
            vi_results.get(deployed.config.name),
            environment,
        )
        report.write_confusion_csv(
            CONFUSION_FILE,
            test_results[deployed.config.name],
        )

    report.write_markdown_report(
        REPORT_FILE,
        read_summary(),
        models,
        test_results,
        vi_results,
        deployed,
        embedding_model,
        environment,
    )

    print_summary(models, test_results, vi_results)

    if deployed and embedding_model:
        print(
            f"\nĐã lưu mô hình {deployed.config.name} vào "
            "models/industry_classifier.joblib"
        )

    print("Đã ghi docs/industry-classification-results.md")

    return 0


if __name__ == "__main__":
    sys.exit(main())
