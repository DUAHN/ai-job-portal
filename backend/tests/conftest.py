import os

# Khóa này chỉ dùng trong môi trường kiểm thử, đặt trước khi import app.
os.environ.setdefault(
    "SECRET_KEY",
    "test-secret-key-not-for-production",
)

# Kiểm thử không tải mô hình ngôn ngữ: chạy bằng cách tính dự phòng cho nhanh.
os.environ.setdefault("MATCH_USE_EMBEDDING_MODEL", "0")

# Kiểm thử không nạp file mô hình phân loại ngành thật. Test nào cần thì tự
# tạo một mô hình nhỏ trong thư mục tạm.
os.environ.setdefault("INDUSTRY_CLASSIFIER_ENABLED", "0")

# Tương tự với mô hình nhóm nghề của tin tuyển dụng (tests/test_job_classifier.py).
os.environ.setdefault("JOB_CLASSIFIER_ENABLED", "0")

# Kiểm thử không đọc file trọng số điểm tổng thật, luôn dùng tỉ lệ mặc định 60/40.
# Test nào cần thì tự tạo file trong thư mục tạm (tests/test_score_weights.py).
os.environ.setdefault("SCORE_WEIGHTS_ENABLED", "0")

# Kiểm thử không gọi LLM thật. Test nào cần thì bật lại và dùng LLM giả.
os.environ.setdefault("LLM_ENABLED", "0")

# Kiểm thử không phụ thuộc vào việc máy đã cài Tesseract hay chưa. Test nào
# cần OCR thì tự bật lại (tests/test_cv_ocr.py).
os.environ.setdefault("OCR_ENABLED", "0")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import config
from app.database import Base, get_db
from app.main import app


# Mỗi test dùng một database SQLite riêng trong bộ nhớ, không ảnh hưởng nhau.
@pytest.fixture()
def session_factory():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )
    Base.metadata.create_all(bind=engine)

    yield TestingSessionLocal

    Base.metadata.drop_all(bind=engine)


# TestClient dùng database tạm ở trên thay cho database thật.
@pytest.fixture()
def client(session_factory):
    def override_get_db():
        database_session = session_factory()

        try:
            yield database_session
        finally:
            database_session.close()

    previous_override = app.dependency_overrides.get(get_db)
    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    if previous_override is None:
        app.dependency_overrides.pop(get_db, None)
    else:
        app.dependency_overrides[get_db] = previous_override


# Không test nào được ghi file vào thư mục uploads thật của dự án.
@pytest.fixture(autouse=True)
def cv_upload_dir(tmp_path, monkeypatch):
    directory = tmp_path / "cvs"
    monkeypatch.setattr(config, "CV_UPLOAD_DIR", directory)

    return directory


# Mô hình phân loại ngành được nạp một lần rồi giữ lại, nên phải xóa bộ nhớ
# đệm giữa các test để test này không dùng nhầm mô hình giả của test khác.
@pytest.fixture(autouse=True)
def reset_industry_classifier():
    from app import industry_classifier

    from app import job_classifier

    industry_classifier.reset_classifier_cache()
    job_classifier.reset_classifier_cache()
    yield
    industry_classifier.reset_classifier_cache()
    job_classifier.reset_classifier_cache()


# Trọng số điểm tổng được đọc một lần rồi giữ lại, nên cũng phải xóa giữa các test.
@pytest.fixture(autouse=True)
def reset_score_weights():
    from app import score_weights

    score_weights.reset_cache()
    yield
    score_weights.reset_cache()


# Kết quả tìm Tesseract được lưu lại cho cả tiến trình, nên phải xóa giữa
# các test để test bật OCR không ảnh hưởng test khác.
@pytest.fixture(autouse=True)
def reset_ocr_cache():
    from app import cv_ocr

    cv_ocr.reset_cache()
    yield
    cv_ocr.reset_cache()


# Chặn mọi lời gọi mạng tới LLM thật. Test cần LLM thì thay bằng hàm giả.
@pytest.fixture(autouse=True)
def block_real_llm(monkeypatch):
    from app import llm_client

    def fail_if_called(*_args, **_kwargs):
        raise AssertionError("Kiểm thử không được gọi LLM thật")

    monkeypatch.setattr(llm_client, "post_chat", fail_if_called)
