# AI Job Portal

Hệ thống đánh giá CV và đề xuất công việc phù hợp cho ứng viên, sử dụng mô hình
ngôn ngữ lớn và xử lý ngôn ngữ tự nhiên.

Kho mã này gồm phần web nền tảng, phần CV, trích xuất thông tin từ CV, so khớp
ngữ nghĩa và đề xuất việc làm, phân loại nhóm ngành của CV bằng mô hình tự huấn
luyện, và lời giải thích điểm phù hợp do LLM viết.

## Trạng thái hiện tại

Các phần sau đã hoàn thiện:

- Đăng ký, đăng nhập, đăng xuất bằng JWT; mật khẩu băm bằng Argon2.
- Ba vai trò: ứng viên, nhà tuyển dụng, quản trị viên.
- Hồ sơ ứng viên và hồ sơ doanh nghiệp.
- Nhà tuyển dụng đăng, sửa, tạm dừng và mở lại tin tuyển dụng.
- Tìm kiếm, lọc theo địa điểm và loại hình, phân trang danh sách việc làm.
- Ứng viên ứng tuyển, xem danh sách đã ứng tuyển và hủy ứng tuyển.
- Nhà tuyển dụng duyệt hoặc từ chối ứng viên; ứng viên thấy trạng thái thật.
- Quản trị viên xem số liệu tổng quan, khóa tài khoản và ẩn tin tuyển dụng.
- Điều hướng nhiều trang, chặn truy cập theo vai trò, trang 403 và 404.
- Kiểm tra dữ liệu nhập ở cả giao diện và API.
- Ứng viên tải lên CV dạng PDF; hệ thống kiểm tra file, lưu vào thư mục local và
  đọc văn bản bằng PyMuPDF.
- CV dạng ảnh (PDF scan, không có lớp văn bản) được đọc bằng OCR Tesseract, hỗ
  trợ tiếng Việt và tiếng Anh.
- Ứng viên xem nội dung đã đọc được, tải lại file PDF gốc và xóa CV.
- Hệ thống tách kỹ năng, học vấn, kinh nghiệm và tóm tắt từ văn bản CV, lưu vào
  bảng `cv_extractions` kèm tên phương pháp đang dùng.
- Ứng viên xem kết quả trích xuất trên trang CV và yêu cầu trích xuất lại.
- So khớp ngữ nghĩa giữa CV và tin tuyển dụng bằng Sentence Transformers, điểm
  tổng hợp từ ngữ nghĩa và kỹ năng (mặc định 60/40, có thể học tỉ lệ từ dữ liệu), danh sách việc làm đề xuất.
- Phân loại nhóm ngành của CV bằng mô hình tự huấn luyện, dùng để lọc tin trước
  khi đề xuất.
- LLM viết lời giải thích bằng tiếng Việt cho điểm phù hợp, hiển thị trên trang
  chi tiết việc làm; không gửi thông tin cá nhân của ứng viên cho LLM.

Chưa thực hiện: Docker, CI/CD, Kubernetes, cloud, triển khai online.

## Công nghệ

| Thành phần | Công nghệ |
|---|---|
| Frontend | React 19, TypeScript, Vite, Tailwind CSS, React Router |
| Backend | Python, FastAPI, SQLAlchemy |
| Database | SQLite |
| Xác thực | Argon2, JWT |
| AI | Sentence Transformers, scikit-learn, LLM qua API (mặc định Google Gemini) |
| Kiểm thử | pytest |

## Cấu trúc thư mục

```
backend/
  app/
    config.py          Đọc biến môi trường
    database.py        Kết nối và phiên làm việc với database
    dependencies.py    Xác thực và kiểm tra vai trò
    security.py        Băm mật khẩu và tạo, đọc JWT
    models.py          Bảng dữ liệu
    schemas.py         Kiểu dữ liệu vào ra và quy tắc kiểm tra
    job_options.py     Danh sách địa điểm và loại hình cố định
    routers/           Các nhóm API
  ml/                  Script huấn luyện mô hình phân loại ngành và đánh giá lời giải thích
  data/                Dữ liệu huấn luyện, không commit (xem data/README.md)
  models/              Mô hình phân loại ngành đã huấn luyện
  tests/               Kiểm thử tự động
  create_admin.py      Tạo tài khoản quản trị viên
frontend/
  src/
    lib/               Gọi API, quy tắc kiểm tra, nhãn trạng thái
    auth/              Trạng thái đăng nhập dùng chung
    components/        Khung trang, chặn theo vai trò, thành phần nhỏ
    pages/             Các trang của website
    types.ts           Kiểu dữ liệu dùng chung
docs/                  Tài liệu đề tài và kiểm thử
```

## Cài đặt lần đầu

Yêu cầu: Python 3.12 trở lên và Node.js 20 trở lên.

### Backend

Mở terminal tại thư mục `backend`:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Tạo file `backend\.env` dựa trên `backend\.env.example`. Sinh khóa ngẫu nhiên cho
`SECRET_KEY`:

```powershell
.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(32))"
```

### OCR cho CV dạng ảnh (không bắt buộc)

Chưa cài Tesseract thì hệ thống vẫn chạy bình thường, chỉ là CV scan sẽ báo
"Chưa đọc được chữ".

1. Tải bộ cài Tesseract cho Windows của UB Mannheim tại
   https://github.com/UB-Mannheim/tesseract/wiki.
2. Khi cài, ở bước chọn thành phần, mở mục **Additional language data** và
   tích **Vietnamese**. Giữ thư mục cài mặc định `C:\Program Files\Tesseract-OCR`.
3. Kiểm tra gói ngôn ngữ, danh sách phải có `vie`:

```powershell
& "C:\Program Files\Tesseract-OCR\tesseract.exe" --list-langs
```

Cài ở thư mục khác thì khai báo `OCR_TESSDATA_DIR` trong `backend\.env`. Chi tiết
xem `docs/ocr.md`.

### Frontend

Mở terminal tại thư mục `frontend`:

```powershell
npm.cmd install
```

Tạo file `frontend\.env.local` dựa trên `frontend\.env.example`:

```env
VITE_API_URL=http://127.0.0.1:8000
```

## Chạy hệ thống

Cần hai terminal chạy song song.

Backend, tại thư mục `backend`:

```powershell
.venv\Scripts\python.exe -m fastapi dev app\main.py
```

Frontend, tại thư mục `frontend`:

```powershell
npm.cmd run dev
```

| Địa chỉ | Nội dung |
|---|---|
| http://localhost:5173 | Website |
| http://127.0.0.1:8000 | API |
| http://127.0.0.1:8000/docs | Tài liệu API tự động |
| http://127.0.0.1:8000/health | Kiểm tra backend còn sống |

Database `backend\job_portal.db` được tạo tự động khi backend khởi động lần đầu.
Xóa file này là làm sạch toàn bộ dữ liệu; backend sẽ tạo lại bảng rỗng ở lần
khởi động sau.

## Tài khoản quản trị viên

Đăng ký công khai chỉ cho phép vai trò ứng viên và nhà tuyển dụng. Tài khoản quản
trị viên được tạo bằng script, tại thư mục `backend`:

```powershell
.venv\Scripts\python.exe create_admin.py
```

Script hỏi email và mật khẩu. Nếu email đã tồn tại, tài khoản đó được nâng lên
quyền quản trị viên và đặt lại mật khẩu.

## Tin tuyển dụng mẫu

Để thử gợi ý và bộ lọc ngành mà không phải nhập tay, nạp tin mẫu từ bộ VietJobs
(tải theo `backend/data/README.md`), tại thư mục `backend`:

```powershell
.venv\Scripts\python.exe seed_jobs.py --per-domain 3
```

Mỗi nhóm nghề có một tài khoản nhà tuyển dụng mẫu `ntd-mau-<nhóm>@example.com`,
mật khẩu `matkhau123` (đổi bằng `--password`). Tin chỉ lấy từ phần kiểm thử của
mô hình nhóm nghề nên mô hình chưa từng học các tin này. Chạy lại không tạo tin
trùng. Xóa toàn bộ tài khoản và tin mẫu:

```powershell
.venv\Scripts\python.exe seed_jobs.py --remove
```

Sau khi nạp nhiều tin, có thể sinh sẵn vector ngữ nghĩa cho các tin để lần tải CV
đầu tiên không phải chờ (không bắt buộc, hệ thống tự sinh khi cần):

```powershell
.venv\Scripts\python.exe build_job_embeddings.py
```

Chỉ dùng trên database thử nghiệm ở máy. Hệ thống so CV với mọi tin đang tuyển
rồi chỉ chấm đầy đủ `MATCH_TOP_K` tin gần nhất (mặc định 200), nên nạp nhiều tin
không làm việc tải CV chậm đi đáng kể.

## Kiểm thử

Backend, tại thư mục `backend`:

```powershell
.venv\Scripts\python.exe -m pytest -q
```

Frontend, tại thư mục `frontend`:

```powershell
npm.cmd run lint
npm.cmd run build
```

Danh sách kiểm thử thủ công nằm ở `docs/manual-testing-checklist.md`.

## Biến môi trường

`backend\.env`:

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `SECRET_KEY` | *(bắt buộc)* | Khóa ký JWT |
| `ALGORITHM` | `HS256` | Thuật toán ký JWT |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | Thời hạn token |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Các địa chỉ frontend được phép gọi API |
| `LLM_API_KEY` | rỗng | Khóa API của LLM. Để trống thì hệ thống vẫn chạy, chỉ chưa có lời giải thích |
| `LLM_BASE_URL` | Gemini | Địa chỉ dịch vụ LLM theo chuẩn OpenAI |
| `LLM_MODEL` | `gemini-3.5-flash-lite` | Tên mô hình LLM |
| `OCR_TESSDATA_DIR` | tự tìm | Thư mục `tessdata` của Tesseract, chỉ cần khi cài ở thư mục khác mặc định |

Các biến còn lại của phần so khớp, phân loại ngành, OCR và LLM xem
`backend/.env.example`, `docs/ocr.md` và `docs/llm-explanation.md`.

`frontend\.env.local`:

| Biến | Ý nghĩa |
|---|---|
| `VITE_API_URL` | Địa chỉ backend |

## Không đưa lên GitHub

- `backend\.env`
- `backend\job_portal.db`
- `frontend\.env.local`
- File CV thật và mọi dữ liệu cá nhân của ứng viên
- Thư mục `uploads/`
- Dữ liệu trong `backend/data/` (bộ ResumeAtlas, CV tiếng Việt tự thu, kết quả chấm
  tay lời giải thích)
- API key của LLM

Các mục trên đã được khai báo trong `.gitignore`.

## Tài liệu

| File | Nội dung |
|---|---|
| `docs/project-scope.md` | Phạm vi đề tài |
| `docs/project-overview.md` | Tổng quan mục tiêu, vai trò và quy trình AI |
| `docs/features-and-api.md` | Chức năng, ma trận phân quyền và danh sách API |
| `docs/ocr.md` | Đọc CV dạng ảnh bằng OCR: cài đặt, cấu hình, cách đánh giá, giới hạn |
| `docs/ocr-results.md` | Kết quả đánh giá OCR trên CV tiếng Việt, do script tạo |
| `docs/cv-extraction.md` | Cách trích xuất thông tin từ CV, giới hạn và hướng nâng cấp |
| `docs/semantic-matching.md` | So khớp ngữ nghĩa giữa CV và tin tuyển dụng |
| `docs/industry-classification.md` | Dữ liệu và mô hình phân loại nhóm ngành của CV |
| `docs/job-classifier-results.md` | Mô hình nhóm nghề riêng cho tin tuyển dụng và so sánh bộ lọc cũ, mới, do script tạo |
| `docs/job-classification-results.md` | Độ chính xác khi phân loại ngành cho tin tuyển dụng (bộ VietJobs), do script tạo |
| `docs/industry-classification-results.md` | Kết quả huấn luyện và so sánh các cấu hình, do script tạo |
| `docs/llm-explanation.md` | Lời giải thích điểm phù hợp bằng LLM: dữ liệu gửi đi, cách lưu, cách đánh giá |
| `docs/llm-explanation-results.md` | Kết quả đánh giá lời giải thích, do script tạo |
| `docs/testing.md` | Cách chạy và phạm vi kiểm thử tự động |
| `docs/manual-testing-checklist.md` | Danh sách kiểm tra thủ công trên trình duyệt |
