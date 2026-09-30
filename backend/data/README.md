# Dữ liệu cho mô hình phân loại nhóm ngành

Toàn bộ thư mục này được `.gitignore` bỏ qua, trừ file này và file mẫu
`labels.example.csv`. Không commit CV thật hay dữ liệu cá nhân.

```
backend/data/
├── raw/
│   └── Resume.csv            tải từ Kaggle
├── processed/                do script tạo ra
│   ├── train.csv
│   ├── test.csv
│   └── dataset_summary.json
└── private/                  CV tiếng Việt tự thu, chỉ giữ ở máy
    ├── cvs/                  file .pdf hoặc .txt
    ├── labels.csv            nhãn ngành của từng file
    └── vi_test.csv           do script tạo ra
```

## 1. Bộ dữ liệu Kaggle

1. Đăng nhập Kaggle, mở bộ **Resume Dataset** (tác giả snehaanbhawal):
   https://www.kaggle.com/datasets/snehaanbhawal/resume-dataset
2. Bấm **Download**, giải nén.
3. Chép file `Resume.csv` vào `backend/data/raw/`. Thư mục `data/` chứa PDF
   trong file nén không cần dùng.

## 2. CV tiếng Việt (không bắt buộc)

1. Đặt 30–50 CV vào `backend/data/private/cvs/`.
2. Chép `labels.example.csv` thành `backend/data/private/labels.csv`, mỗi dòng
   ghi tên file và một nhãn trong 24 ngành bên dưới.

## 3. Chạy script

Từ thư mục `backend`:

```powershell
.venv\Scripts\python.exe -m ml.prepare_data
```

## 24 nhãn ngành

| Nhãn | Tên tiếng Việt |
|---|---|
| ACCOUNTANT | Kế toán |
| ADVOCATE | Luật |
| AGRICULTURE | Nông nghiệp |
| APPAREL | May mặc, thời trang |
| ARTS | Nghệ thuật |
| AUTOMOBILE | Ô tô |
| AVIATION | Hàng không |
| BANKING | Ngân hàng |
| BPO | Dịch vụ thuê ngoài (BPO) |
| BUSINESS-DEVELOPMENT | Phát triển kinh doanh |
| CHEF | Đầu bếp, ẩm thực |
| CONSTRUCTION | Xây dựng |
| CONSULTANT | Tư vấn |
| DESIGNER | Thiết kế |
| DIGITAL-MEDIA | Truyền thông số |
| ENGINEERING | Kỹ thuật |
| FINANCE | Tài chính |
| FITNESS | Thể hình, thể thao |
| HEALTHCARE | Y tế, chăm sóc sức khỏe |
| HR | Nhân sự |
| INFORMATION-TECHNOLOGY | Công nghệ thông tin |
| PUBLIC-RELATIONS | Quan hệ công chúng |
| SALES | Bán hàng |
| TEACHER | Giáo dục |

## Đánh giá lời giải thích bằng LLM

Script `ml/evaluate_explanations.py` ghi kết quả vào `backend/data/explanation_eval/`
(không commit):

- `results.json`: lời giải thích và kết quả kiểm tra tự động của từng ca.
- `review.csv`: bảng để chấm tay ba cột `dung_du_lieu`, `huu_ich`, `de_hieu`
  theo thang 1–5.

Dữ liệu đầu vào là các ca tổng hợp trong `backend/ml/explanation_cases.json`,
không cần tải thêm gì.

## Đánh giá OCR

Script `ml/evaluate_ocr.py` dùng lại tập CV tiếng Việt ở `backend/data/private/`
và ghi kết quả vào `backend/data/ocr_eval/` (không commit):

- `results.json`: số liệu của từng CV, đánh mã `vi-001`, `vi-002`...
- `images/`: các PDF ảnh đã tạo, chỉ có khi chạy với `--save-images`.

Báo cáo tổng hợp ghi vào `docs/ocr-results.md`, không chứa nội dung CV.

## Tin tuyển dụng VietJobs

Dùng cho script `ml/evaluate_job_classification.py`, đo độ chính xác của mô hình
phân loại ngành trên tin tuyển dụng. Bộ dữ liệu công khai trên Hugging Face
(`dinhieufam/VietJobs`), không chứa thông tin cá nhân.

Cách tải, tại thư mục `backend`:

```powershell
.venv\Scripts\python.exe -c "from huggingface_hub import snapshot_download; snapshot_download('dinhieufam/VietJobs', repo_type='dataset', local_dir='data/raw/vietjobs')"
```

Hoặc mở https://huggingface.co/datasets/dinhieufam/VietJobs, vào tab
**Files and versions**, tải file `.csv` và chép vào `backend/data/raw/vietjobs/`.

Script ghi kết quả chi tiết vào `backend/data/job_eval/` (không commit).

Script `ml/train_job_classifier.py` dùng cùng file VietJobs, lưu vector đã sinh
vào `backend/data/job_eval/embeddings-*.npz` để các lần chạy sau nhanh hơn.

## So sánh điểm ngữ nghĩa

Script `ml/compare_semantic_scoring.py` cần `processed/test.csv` (chạy
`ml.prepare_data` trước) và file VietJobs trong `raw/vietjobs/`. Kết quả chi tiết
ghi vào `backend/data/semantic_eval/results.json` (không commit), báo cáo số liệu
ở `docs/semantic-scoring-comparison.md`.
