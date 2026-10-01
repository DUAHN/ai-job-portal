# Dữ liệu cho mô hình phân loại nhóm ngành

Toàn bộ thư mục này được `.gitignore` bỏ qua, trừ file này và file mẫu
`labels.example.csv`. Không commit CV thật hay dữ liệu cá nhân.

```
backend/data/
├── raw/
│   └── resume_atlas.csv      tải bằng ml.download_resume_atlas
├── processed/                do script tạo ra
│   ├── train.csv
│   ├── test.csv
│   └── dataset_summary.json
└── private/                  CV tiếng Việt tự thu, chỉ giữ ở máy
    ├── cvs/                  file .pdf hoặc .txt
    ├── labels.csv            nhãn ngành của từng file
    └── vi_test.csv           do script tạo ra
```

## 1. Bộ dữ liệu ResumeAtlas

Bộ công khai trên Hugging Face (`ahmedheakl/resume-atlas`, giấy phép MIT), khoảng
13 nghìn CV tiếng Anh thuộc 43 nhóm ngành. Tải bằng script, tại thư mục `backend`:

```powershell
.venv\Scripts\python.exe -m ml.download_resume_atlas
```

File lưu ở `backend/data/raw/resume_atlas.csv` (khoảng 54 MB, hai cột `Category`
và `Text`). Dùng `--force` để tải lại.

## 2. CV tiếng Việt (không bắt buộc)

1. Đặt 30–50 CV vào `backend/data/private/cvs/`.
2. Chép `labels.example.csv` thành `backend/data/private/labels.csv`, mỗi dòng
   ghi tên file và một nhãn trong 43 ngành bên dưới.

Nếu `labels.csv` còn dùng 24 nhãn cũ của bộ Kaggle, chạy
`.venv\Scripts\python.exe -m ml.convert_vi_labels` để đổi tự động (có sao lưu
`labels.legacy.csv`). Các nhãn cũ có nhiều lựa chọn mới (ENGINEERING,
BUSINESS-DEVELOPMENT) được giữ nguyên và in ra để tự chọn.

## 3. Chạy script

Từ thư mục `backend`:

```powershell
.venv\Scripts\python.exe -m ml.prepare_data
```

Script bỏ nhãn lạ, CV quá ngắn, CV trùng nội dung, CV gần trùng (cùng 50 từ đầu)
và CV bị gán nhiều nhãn khác nhau, rồi chia 80% huấn luyện, 20% kiểm thử theo
từng ngành.

## 43 nhãn ngành và nhóm cha

Bộ lọc tin tuyển dụng so khớp theo nhóm cha, nên nhầm giữa hai nhãn cùng nhóm
(ví dụ Java và .NET) không làm mất tin.

| Nhóm cha | Nhãn | Tên tiếng Việt |
|---|---|---|
| Công nghệ thông tin | INFORMATION-TECHNOLOGY | Công nghệ thông tin |
|  | PYTHON-DEVELOPER | Lập trình Python |
|  | JAVA-DEVELOPER | Lập trình Java |
|  | DOTNET-DEVELOPER | Lập trình .NET |
|  | REACT-DEVELOPER | Lập trình React |
|  | WEB-DESIGNING | Thiết kế web |
|  | SAP-DEVELOPER | Lập trình SAP |
|  | DEVOPS | DevOps |
|  | TESTING | Kiểm thử phần mềm |
|  | NETWORK-SECURITY-ENGINEER | Kỹ sư an ninh mạng |
|  | BLOCKCHAIN | Blockchain |
| Dữ liệu | DATA-SCIENCE | Khoa học dữ liệu |
|  | SQL-DEVELOPER | Lập trình SQL |
|  | DATABASE | Cơ sở dữ liệu |
|  | ETL-DEVELOPER | Lập trình ETL |
| Kỹ thuật điện, cơ khí | ELECTRICAL-ENGINEERING | Kỹ thuật điện |
|  | MECHANICAL-ENGINEER | Kỹ sư cơ khí |
| Xây dựng, kiến trúc | BUILDING-AND-CONSTRUCTION | Xây dựng |
|  | CIVIL-ENGINEER | Kỹ sư dân dụng |
|  | ARCHITECTURE | Kiến trúc |
| Thiết kế, nghệ thuật | DESIGNING | Thiết kế |
|  | ARTS | Nghệ thuật |
| Truyền thông | DIGITAL-MEDIA | Truyền thông số |
|  | PUBLIC-RELATIONS | Quan hệ công chúng |
| Tài chính, kế toán, ngân hàng | FINANCE | Tài chính |
|  | BANKING | Ngân hàng |
|  | ACCOUNTANT | Kế toán |
| Bán hàng, dịch vụ khách hàng | SALES | Bán hàng |
|  | BPO | Dịch vụ thuê ngoài (BPO) |
| Tư vấn, phân tích nghiệp vụ | CONSULTANT | Tư vấn |
|  | BUSINESS-ANALYST | Phân tích nghiệp vụ |
| Quản lý, điều hành | MANAGEMENT | Quản lý |
|  | OPERATIONS-MANAGER | Quản lý vận hành |
|  | PMO | Quản lý dự án (PMO) |
| Nhân sự | HUMAN-RESOURCES | Nhân sự |
| Pháp lý | ADVOCATE | Luật |
| Giáo dục | EDUCATION | Giáo dục |
| Y tế, sức khỏe | HEALTH-AND-FITNESS | Y tế, sức khỏe, thể hình |
| Ẩm thực | FOOD-AND-BEVERAGES | Ẩm thực, đồ uống |
| Nông nghiệp | AGRICULTURE | Nông nghiệp |
| Sản xuất ô tô, may mặc | AUTOMOBILE | Ô tô |
|  | APPAREL | May mặc, thời trang |
| Hàng không | AVIATION | Hàng không |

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
