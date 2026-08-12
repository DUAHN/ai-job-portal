# AI Job Portal

Website tìm kiếm và tuyển dụng việc làm tích hợp AI để phân tích CV, đánh giá mức độ phù hợp và đề xuất việc làm.

## Vai trò người dùng

- Ứng viên
- Nhà tuyển dụng
- Quản trị viên

## Công nghệ

- Frontend: React, TypeScript, Vite và Tailwind CSS
- Backend: Python và FastAPI
- Database: SQLite
- AI: PyMuPDF và Sentence Transformers

## Chạy backend

Mở terminal tại thư mục `backend`:

```powershell
.venv\Scripts\python.exe -m fastapi dev app\main.py
```

Các địa chỉ:

- API: http://127.0.0.1:8000
- Kiểm tra trạng thái: http://127.0.0.1:8000/health
- Tài liệu API: http://127.0.0.1:8000/docs

## Cấu hình frontend

Tạo file `frontend/.env.local` dựa trên `frontend/.env.example`:

```env
VITE_API_URL=http://127.0.0.1:8000
```

## Chạy frontend

Mở terminal khác tại thư mục `frontend`:

```powershell
npm.cmd run dev
```

Mở website tại http://localhost:5173.

## Kiểm tra frontend

```powershell
npm.cmd run lint
npm.cmd run build
```

## Trạng thái

Đã hoàn thành nền móng frontend–backend và kết nối API kiểm tra trạng thái.