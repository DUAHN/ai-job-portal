# Tổng quan dự án AI Job Portal

## 1. Mục tiêu

Xây dựng website tìm kiếm và tuyển dụng việc làm chạy trên máy local.

Hệ thống sử dụng AI để:

- Đọc thông tin từ CV PDF.
- Nhận diện kỹ năng, học vấn và kinh nghiệm.
- Đề xuất việc làm phù hợp với ứng viên.
- Giải thích lý do phù hợp.
- Cho biết những kỹ năng ứng viên còn thiếu.

## 2. Vai trò người dùng

Hệ thống có ba vai trò:

### Ứng viên

- Đăng ký và đăng nhập.
- Quản lý hồ sơ cá nhân.
- Upload CV PDF.
- Tìm kiếm và lọc việc làm.
- Lưu việc làm yêu thích.
- Nhận đề xuất việc làm từ AI.
- Ứng tuyển.
- Theo dõi trạng thái ứng tuyển.

### Nhà tuyển dụng

- Đăng ký và đăng nhập.
- Tạo hồ sơ công ty.
- Đăng và quản lý tin tuyển dụng.
- Xem danh sách ứng viên.
- Xem mức độ phù hợp của ứng viên.
- Cập nhật trạng thái ứng tuyển.

### Quản trị viên

- Quản lý tài khoản người dùng.
- Khóa và mở khóa tài khoản.
- Duyệt hồ sơ công ty.
- Duyệt, từ chối hoặc ẩn tin tuyển dụng.
- Quản lý danh mục nghề nghiệp và kỹ năng.
- Xem thống kê hệ thống.
- Xem lịch sử thao tác quản trị.

## 3. Chức năng AI bắt buộc

- Trích xuất văn bản từ CV PDF.
- Nhận diện kỹ năng và kinh nghiệm.
- Tính điểm phù hợp giữa CV và việc làm.
- Xếp hạng danh sách việc làm.
- Giải thích kết quả đề xuất.
- Phân tích kỹ năng còn thiếu.

## 4. Chức năng AI mở rộng

Chỉ thực hiện khi các chức năng bắt buộc đã hoàn thành:

- Thu thập phản hồi về kết quả đề xuất.
- Tạo dữ liệu CV–việc làm có gán nhãn.
- Huấn luyện mô hình dự đoán mức độ phù hợp.
- So sánh mô hình đã huấn luyện với công thức chấm điểm ban đầu.

## 5. Công nghệ

### Frontend

- React
- TypeScript
- Tailwind CSS

### Backend

- Python
- FastAPI
- SQLite

### AI

- PyMuPDF
- Sentence Transformers
- scikit-learn

## 6. Phạm vi hiện tại

Website chỉ cần chạy trên máy local.

Chưa thực hiện:

- Docker.
- CI/CD.
- Triển khai online.
- Domain và HTTPS.
- Mobile app.
- Chatbot.
- Chat thời gian thực.
- Gửi email thật.
- Đăng nhập Google.
- Web scraping.
- Đa ngôn ngữ.

## 7. Tiêu chí hoàn thành

Website được xem là hoàn thành khi:

1. Ba vai trò đăng nhập và sử dụng đúng quyền.
2. Ứng viên có thể upload CV và ứng tuyển.
3. Nhà tuyển dụng có thể đăng việc và quản lý ứng viên.
4. Admin có thể quản lý người dùng, công ty và việc làm.
5. AI có thể đề xuất và giải thích việc làm phù hợp.
6. Các luồng chính hoạt động ổn định trên local.
7. Giao diện hoạt động tốt trên laptop và điện thoại.