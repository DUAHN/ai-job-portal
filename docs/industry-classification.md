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

Phần này sẽ được bổ sung cùng script huấn luyện.
