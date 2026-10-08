import os
from pathlib import Path

from dotenv import load_dotenv


# Đọc các biến cấu hình riêng từ backend/.env.
load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")

if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY chưa được cấu hình trong backend/.env")

ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
)

# Các địa chỉ frontend được phép gọi API, phân cách bằng dấu phẩy.
# Khi triển khai thật chỉ cần đổi biến môi trường, không phải sửa code.
DEFAULT_CORS_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173"

CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", DEFAULT_CORS_ORIGINS).split(",")
    if origin.strip()
]

# Thư mục gốc của backend, dùng để tính các đường dẫn mặc định.
BACKEND_DIR = Path(__file__).resolve().parent.parent

# Nơi lưu file CV trên máy. Thư mục uploads đã được .gitignore bỏ qua.
CV_UPLOAD_DIR = Path(
    os.getenv("CV_UPLOAD_DIR", str(BACKEND_DIR / "uploads" / "cvs"))
)

# Dung lượng tối đa cho một file CV.
CV_MAX_SIZE_MB = int(os.getenv("CV_MAX_SIZE_MB", "5"))
CV_MAX_SIZE_BYTES = CV_MAX_SIZE_MB * 1024 * 1024

# Giai đoạn này chỉ nhận PDF.
CV_ALLOWED_EXTENSIONS = {".pdf"}
CV_ALLOWED_CONTENT_TYPES = {"application/pdf"}


# ---- OCR cho CV dạng ảnh (PDF scan) ----

# Đặt OCR_ENABLED=0 để tắt OCR. Kiểm thử tắt mặc định để không phụ thuộc
# vào việc máy đã cài Tesseract hay chưa.
OCR_ENABLED = os.getenv(
    "OCR_ENABLED",
    "1",
).strip().lower() not in {"0", "false", "no"}

# Ngôn ngữ Tesseract dùng để nhận dạng, nối bằng dấu cộng. Phải có đủ file
# .traineddata của từng ngôn ngữ, thiếu thì OCR bị tắt. Gói tiếng Việt đọc
# được cả chữ tiếng Anh; ghép thêm "eng" lại làm tiêu đề viết hoa dễ mất dấu.
OCR_LANGUAGE = os.getenv("OCR_LANGUAGE", "vie").strip() or "vie"

# Độ phân giải khi chuyển trang PDF thành ảnh. 300 dpi đọc chữ nhỏ tốt hơn
# nhưng chậm hơn.
OCR_DPI = int(os.getenv("OCR_DPI", "300"))

# Chỉ đọc tối đa chừng này trang đầu, CV thường không dài hơn.
OCR_MAX_PAGES = int(os.getenv("OCR_MAX_PAGES", "5"))

# Thư mục tessdata của Tesseract. Để trống thì hệ thống tự tìm, gồm cả nơi
# cài mặc định trên Windows (C:\Program Files\Tesseract-OCR\tessdata).
OCR_TESSDATA_DIR = os.getenv("OCR_TESSDATA_DIR", "").strip()

# Đường dẫn chương trình tesseract. Để trống thì hệ thống tự tìm trong PATH
# và nơi cài mặc định trên Windows (C:\Program Files\Tesseract-OCR).
OCR_TESSERACT_CMD = os.getenv("OCR_TESSERACT_CMD", "").strip()


# ---- So khớp ngữ nghĩa giữa CV và tin tuyển dụng ----

# Mô hình Sentence Transformers dùng để sinh vector cho văn bản.
# Mô hình đa ngôn ngữ nên hiểu được cả CV tiếng Việt lẫn tiếng Anh.
# Lần chạy đầu tiên sẽ tải mô hình về máy, các lần sau dùng bản đã tải.
MATCH_EMBEDDING_MODEL = os.getenv(
    "MATCH_EMBEDDING_MODEL",
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
)

# Đặt MATCH_USE_EMBEDDING_MODEL=0 để bỏ qua mô hình và dùng cách tính
# dự phòng. Kiểm thử luôn chạy ở chế độ này để không phải tải mô hình.
MATCH_USE_EMBEDDING_MODEL = os.getenv(
    "MATCH_USE_EMBEDDING_MODEL",
    "1",
).strip().lower() not in {"0", "false", "no"}

# Chấm hai bước: so vector của CV với mọi tin đang tuyển (đã qua bộ lọc nhóm
# ngành), chỉ lấy chừng này tin giống nhất để tính điểm kỹ năng, điểm tổng và
# lưu kết quả. Chỉ áp dụng khi dùng được mô hình embedding.
MATCH_TOP_K = max(1, int(os.getenv("MATCH_TOP_K", "200")))

# Trọng số điểm ngữ nghĩa và điểm kỹ năng trong điểm tổng, do script
# ml/learn_score_weights.py học từ dữ liệu. Thiếu file, file của mô hình
# embedding khác, hoặc đặt SCORE_WEIGHTS_ENABLED=0 thì dùng tỉ lệ mặc định 60/40
# (app/score_weights.py).
SCORE_WEIGHTS_PATH = Path(
    os.getenv(
        "SCORE_WEIGHTS_PATH",
        str(BACKEND_DIR / "models" / "score_weights.json"),
    )
)

SCORE_WEIGHTS_ENABLED = os.getenv(
    "SCORE_WEIGHTS_ENABLED",
    "1",
).strip().lower() not in {"0", "false", "no"}


# ---- Phân loại nhóm ngành của CV ----

# File mô hình do script ml/train.py tạo ra và được commit cùng source.
INDUSTRY_MODEL_PATH = Path(
    os.getenv(
        "INDUSTRY_MODEL_PATH",
        str(BACKEND_DIR / "models" / "industry_classifier.joblib"),
    )
)

# Đặt INDUSTRY_CLASSIFIER_ENABLED=0 để tắt phân loại. Kiểm thử tắt mặc định
# để không nạp file mô hình thật.
INDUSTRY_CLASSIFIER_ENABLED = os.getenv(
    "INDUSTRY_CLASSIFIER_ENABLED",
    "1",
).strip().lower() not in {"0", "false", "no"}

# Mô hình nhóm nghề riêng cho tin tuyển dụng, do ml/train_job_classifier.py
# học từ bộ VietJobs. Thiếu file hoặc đặt JOB_CLASSIFIER_ENABLED=0 thì hệ thống
# quay về dùng mô hình ngành của CV để đoán ngành của tin như trước.
JOB_MODEL_PATH = Path(
    os.getenv(
        "JOB_MODEL_PATH",
        str(BACKEND_DIR / "models" / "job_classifier.joblib"),
    )
)

JOB_CLASSIFIER_ENABLED = os.getenv(
    "JOB_CLASSIFIER_ENABLED",
    "1",
).strip().lower() not in {"0", "false", "no"}

# Lọc tin tuyển dụng theo nhóm ngành trước khi chấm điểm. Các ngưỡng được
# chọn từ bảng "Ngưỡng độ tin cậy" trong docs/industry-classification-results.md.
# Chỉ lọc khi độ tin cậy của CV đạt mức này.
INDUSTRY_FILTER_MIN_CONFIDENCE = float(
    os.getenv("INDUSTRY_FILTER_MIN_CONFIDENCE", "0.5")
)

# Số ngành cao nhất của CV và của tin được đem ra so.
INDUSTRY_FILTER_TOP_LABELS = int(os.getenv("INDUSTRY_FILTER_TOP_LABELS", "2"))

# Lọc xong còn ít tin hơn mức này thì bỏ lọc, chấm toàn bộ.
INDUSTRY_FILTER_MIN_JOBS = int(os.getenv("INDUSTRY_FILTER_MIN_JOBS", "3"))

# CV có độ tin cậy dưới INDUSTRY_FILTER_MIN_CONFIDENCE vẫn được lọc, nhưng theo
# xác suất cộng dồn: lấy các ngành cao nhất cho tới khi tổng xác suất đạt mức
# này. Trong INDUSTRY_FILTER_MAX_LABELS ngành đầu mà tổng chưa đạt thì CV quá
# mơ hồ, không lọc.
INDUSTRY_FILTER_CUMULATIVE_PROB = float(
    os.getenv("INDUSTRY_FILTER_CUMULATIVE_PROB", "0.8")
)

INDUSTRY_FILTER_MAX_LABELS = int(os.getenv("INDUSTRY_FILTER_MAX_LABELS", "5"))


# ---- LLM sinh lời giải thích cho điểm phù hợp ----

# Gọi LLM theo chuẩn OpenAI (chat completions). Gemini, OpenAI và Ollama đều
# hỗ trợ chuẩn này, nên đổi dịch vụ chỉ cần sửa backend/.env.
# Để trống LLM_API_KEY thì hệ thống vẫn chạy, chỉ là chưa có lời giải thích.
LLM_API_KEY = os.getenv("LLM_API_KEY", "").strip()

LLM_BASE_URL = os.getenv(
    "LLM_BASE_URL",
    "https://generativelanguage.googleapis.com/v1beta/openai",
).strip().rstrip("/")

LLM_MODEL = os.getenv("LLM_MODEL", "gemini-3.5-flash-lite").strip()

# Đặt LLM_ENABLED=0 để tắt hẳn phần lời giải thích. Kiểm thử tắt mặc định.
LLM_ENABLED = os.getenv(
    "LLM_ENABLED",
    "1",
).strip().lower() not in {"0", "false", "no"}

# Thời gian chờ tối đa cho một lần gọi, quá thì bỏ qua và báo chưa có.
LLM_TIMEOUT_SECONDS = float(os.getenv("LLM_TIMEOUT_SECONDS", "30"))

# Giới hạn độ dài câu trả lời. Để dư vì một số mô hình tính cả phần suy luận.
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "1024"))

LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.3"))

# Mức suy luận (low, medium, high...). Để trống thì không gửi tham số này.
LLM_REASONING_EFFORT = os.getenv("LLM_REASONING_EFFORT", "").strip()
