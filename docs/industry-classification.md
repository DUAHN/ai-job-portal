# Phân loại nhóm ngành của CV

Đây là mô hình tự huấn luyện đầu tiên của đề tài. Mô hình nhận văn bản CV và
trả về một nhóm ngành kèm độ tin cậy. Kết quả được dùng để lọc trước danh sách
tin tuyển dụng, trước khi chấm điểm ngữ nghĩa.

Phương án đã chốt:

- Vector hóa văn bản bằng `app/embedding.py` đã có, rồi huấn luyện bộ phân loại
  scikit-learn (Logistic Regression hoặc SVM).
- Không fine-tune Sentence Transformers, không huấn luyện LLM.
- Giữ nguyên 24 ngành của bộ dữ liệu gốc (`app/industry_labels.py`).

## Dữ liệu

| Nguồn | Vai trò | Nơi lưu |
|---|---|---|
| Kaggle Resume Dataset (`Resume.csv`, khoảng 2400 CV tiếng Anh) | Huấn luyện (80%) và kiểm thử (20%) | `backend/data/raw/` |
| 30–50 CV tiếng Việt tự thu, tự gán nhãn | Chỉ kiểm thử, không đưa vào huấn luyện | `backend/data/private/` |

Toàn bộ `backend/data/` nằm trong `.gitignore`, chỉ trừ `README.md` và file mẫu
`labels.example.csv`. Cách tải dữ liệu và đặt file xem `backend/data/README.md`.

## Chuẩn bị dữ liệu

```powershell
.venv\Scripts\python.exe -m ml.prepare_data
```

Script `backend/ml/prepare_data.py` làm lần lượt:

1. Đọc cột `Resume_str` và `Category` của `Resume.csv`.
2. Làm sạch văn bản bằng `app/industry_text.py`: chuẩn hóa Unicode, bỏ ký tự
   điều khiển, email, đường link, số điện thoại và khoảng trắng thừa. Hàm này
   được dùng lại khi dự đoán nên văn bản luôn được xử lý giống nhau.
3. Loại dòng có nhãn không thuộc 24 ngành, CV dưới 30 từ và CV trùng nội dung.
4. Chia 80/20 theo tỉ lệ từng ngành (stratified), hạt giống ngẫu nhiên 42.
5. Đọc CV tiếng Việt trong `data/private/cvs/` theo nhãn trong
   `data/private/labels.csv`. Bản ghi được đánh mã `vi-001`, `vi-002`... để tên
   file không xuất hiện trong kết quả.

| File tạo ra | Nội dung |
|---|---|
| `data/processed/train.csv` | Tập huấn luyện, gồm các cột `id`, `label`, `text` |
| `data/processed/test.csv` | Tập kiểm thử |
| `data/processed/dataset_summary.json` | Số dòng bị loại và số CV từng ngành, dùng cho báo cáo |
| `data/private/vi_test.csv` | Tập kiểm thử CV tiếng Việt |

## Huấn luyện và đánh giá

```powershell
.venv\Scripts\python.exe -m ml.train
```

### Vector hóa

| Đầu vào | Cách làm |
|---|---|
| TF-IDF | Từ đơn và cặp từ, bỏ từ xuất hiện dưới 2 CV hoặc trên 90% CV, tối đa 50.000 đặc trưng, tần suất lấy log |
| Embedding | `app/industry_features.py`: chia CV thành các đoạn 80 từ, lấy tối đa 8 đoạn đầu, sinh vector từng đoạn bằng `app/embedding.py`, lấy trung bình rồi chuẩn hóa độ dài 1 |

Phải chia đoạn vì mô hình `paraphrase-multilingual-MiniLM-L12-v2` chỉ đọc
khoảng 128 token đầu của mỗi văn bản. Nếu đưa nguyên CV vào, mô hình chỉ thấy
vài dòng đầu.

Vector sinh ra được lưu tạm ở `data/processed/embeddings-*.npz` và
`data/private/embeddings-vi.npz`. Lần chạy sau dùng lại nếu dữ liệu và mô hình
không đổi.

### Bốn cấu hình so sánh

| Cấu hình | Bộ phân loại | Được đưa vào hệ thống |
|---|---|---|
| `tfidf-logreg` | Logistic Regression | Không, chỉ làm mốc |
| `tfidf-svm` | LinearSVC, hiệu chỉnh xác suất bằng `CalibratedClassifierCV` | Không, chỉ làm mốc |
| `embedding-logreg` | Logistic Regression | Có thể |
| `embedding-svm` | LinearSVC, hiệu chỉnh xác suất | Có thể |

- Mọi bộ phân loại dùng `class_weight="balanced"` vì BPO và AUTOMOBILE có ít
  CV hơn hẳn các ngành khác.
- Hệ số C được chọn trong {0.1, 1, 10, 100} bằng kiểm định chéo 5 phần trên tập
  huấn luyện, theo macro F1. Tập kiểm thử không tham gia vào việc chọn.
- Mô hình đưa vào hệ thống là cấu hình embedding có macro F1 kiểm định chéo cao
  hơn. Không chọn cấu hình TF-IDF vì từ vựng của nó chỉ gồm từ tiếng Anh.

### Chỉ số đánh giá

- Accuracy, precision, recall, F1 trung bình macro (các ngành có trọng số như
  nhau) và weighted.
- Top-2 accuracy: nhãn đúng nằm trong hai ngành có xác suất cao nhất. Đây là
  chỉ số sát với cách hệ thống lọc tin tuyển dụng.
- Ma trận nhầm lẫn 24 × 24 và các cặp ngành hay bị nhầm.
- Đánh giá riêng trên tập CV tiếng Việt.

### File tạo ra

| File | Commit | Nội dung |
|---|---|---|
| `backend/models/industry_classifier.joblib` | Có | Mô hình được chọn kèm thông tin cần để dự đoán |
| `backend/models/industry_classifier.json` | Có | Thông tin mô hình dạng đọc được |
| `docs/industry-classification-results.md` | Có | Bảng dữ liệu, bảng so sánh, chỉ số từng ngành, ma trận nhầm lẫn |
| `docs/industry-classification-confusion.csv` | Có | Ma trận nhầm lẫn để vẽ biểu đồ trong Excel hoặc Word |

Các file trên chỉ chứa số liệu tổng hợp và tham số mô hình, không chứa nội dung
CV. Mô hình được học từ bộ dữ liệu công khai, không dùng CV tiếng Việt.

## Dự đoán trong hệ thống

| File | Vai trò |
|---|---|
| `app/industry_classifier.py` | Nạp file mô hình một lần, dự đoán ngành, độ tin cậy và ba ngành cao nhất |
| `app/classification_service.py` | Chạy dự đoán cho một CV và lưu vào bảng `cv_classifications` |
| `app/routers/cvs.py` | Gọi phân loại khi tải CV lên; API `GET` và `POST /candidate/cv/classification` |

Mô hình chỉ được dùng khi khớp với cấu hình lúc huấn luyện: cùng phiên bản định
dạng file, cùng mô hình embedding, cùng cách chia đoạn. Nếu không khớp, hoặc
thiếu file, hoặc mô hình Sentence Transformers không chạy, module trả về `None`
và CV đơn giản là chưa có nhóm ngành. Các chức năng khác vẫn chạy bình thường.

CV dưới 20 từ sau khi làm sạch không được phân loại.

| Biến môi trường | Mặc định | Ý nghĩa |
|---|---|---|
| `INDUSTRY_MODEL_PATH` | `backend/models/industry_classifier.joblib` | Đường dẫn file mô hình |
| `INDUSTRY_CLASSIFIER_ENABLED` | `1` | Đặt `0` để tắt phân loại |

### Giới hạn

- Tập CV tiếng Việt hiện là CV tổng hợp do AI tạo (xem `data/private/NGUON.md`
  trên máy), không phải CV thật. Kết quả trên tập này chỉ mang tính tham khảo.
- BPO chỉ có 4 CV và AUTOMOBILE 7 CV trong tập kiểm thử, nên chỉ số của hai
  ngành này dao động mạnh.
