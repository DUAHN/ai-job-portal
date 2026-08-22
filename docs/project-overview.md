# Tổng quan dự án đánh giá CV và đề xuất việc làm

## 1. Tên đề tài

**Xây dựng hệ thống đánh giá CV và đề xuất công việc phù hợp cho ứng viên sử dụng mô hình ngôn ngữ lớn và xử lý ngôn ngữ tự nhiên.**

Các lĩnh vực trọng tâm:

- Natural Language Processing (NLP).
- Large Language Model (LLM).
- Information Extraction.
- Semantic Matching.
- Recommendation System.
- Web Application.

## 2. Mục tiêu

Xây dựng một ứng dụng web chạy ổn định trên máy local, cho phép ứng viên tải CV PDF và nhận danh sách công việc được xếp hạng theo mức độ phù hợp.

Hệ thống sử dụng NLP và LLM để:

- Đọc và trích xuất văn bản từ CV PDF.
- Xác định kỹ năng, học vấn và kinh nghiệm.
- Chuẩn hóa thông tin không có cấu trúc trong CV.
- So khớp ngữ nghĩa giữa CV và mô tả việc làm.
- Chấm điểm và xếp hạng công việc phù hợp.
- Giải thích lý do phù hợp.
- Phân tích kỹ năng ứng viên còn thiếu.

## 3. Vai trò người dùng

Hệ thống có ba vai trò.

### 3.1. Ứng viên

- Đăng ký, đăng nhập và quản lý hồ sơ cá nhân.
- Tải CV định dạng PDF.
- Xem thông tin được trích xuất từ CV.
- Tìm kiếm và lọc việc làm.
- Nhận danh sách công việc do hệ thống đề xuất.
- Xem điểm phù hợp, lý do phù hợp và kỹ năng còn thiếu.
- Lưu việc làm yêu thích.
- Ứng tuyển và theo dõi trạng thái ứng tuyển.

### 3.2. Nhà tuyển dụng

- Đăng ký, đăng nhập và tạo hồ sơ doanh nghiệp.
- Đăng và quản lý tin tuyển dụng.
- Xem danh sách ứng viên đã ứng tuyển.
- Xem mức độ phù hợp giữa CV và công việc.
- Cập nhật trạng thái ứng tuyển.

### 3.3. Quản trị viên

- Quản lý và khóa hoặc mở khóa tài khoản.
- Quản lý hồ sơ doanh nghiệp.
- Duyệt, từ chối hoặc ẩn tin tuyển dụng.
- Quản lý dữ liệu nghề nghiệp và kỹ năng.
- Theo dõi trạng thái xử lý CV.
- Xem thống kê và lịch sử hoạt động của hệ thống.

## 4. Quy trình AI chính

1. Ứng viên tải CV PDF.
2. PyMuPDF đọc văn bản trong CV.
3. NLP/LLM trích xuất kỹ năng, học vấn và kinh nghiệm.
4. Hệ thống chuẩn hóa kết quả thành dữ liệu có cấu trúc.
5. Sentence Transformers tạo biểu diễn ngữ nghĩa cho CV và việc làm.
6. Hệ thống tính điểm semantic matching và mức độ phù hợp kỹ năng.
7. Recommendation System tổng hợp điểm và xếp hạng việc làm.
8. LLM hoặc cơ chế dựa trên quy tắc tạo lời giải thích và danh sách kỹ năng còn thiếu.

## 5. Chức năng AI bắt buộc

- Trích xuất văn bản từ CV PDF.
- Trích xuất kỹ năng, học vấn và kinh nghiệm.
- So khớp ngữ nghĩa giữa CV và việc làm.
- Tính điểm phù hợp theo thang điểm xác định.
- Xếp hạng danh sách công việc.
- Giải thích kết quả đề xuất.
- Phân tích kỹ năng còn thiếu.
- Ghi nhận tên hoặc phiên bản mô hình tạo kết quả để hỗ trợ kiểm tra.

## 6. Chức năng mở rộng

Chỉ thực hiện khi các chức năng bắt buộc đã ổn định:

- Thu thập phản hồi của ứng viên về kết quả đề xuất.
- Tạo bộ dữ liệu CV–việc làm có gán nhãn.
- Thử nghiệm mô hình dự đoán bằng scikit-learn.
- So sánh mô hình thử nghiệm với phương pháp chấm điểm ban đầu.
- Đánh giá chất lượng đề xuất bằng các chỉ số phù hợp.

Chưa đặt mục tiêu huấn luyện một LLM riêng.

## 7. Công nghệ

### Frontend

- React 19.
- TypeScript.
- Vite 8.
- Tailwind CSS.

### Backend và dữ liệu

- Python 3.14.
- FastAPI.
- SQLAlchemy.
- SQLite.
- JWT cho phiên đăng nhập.
- Argon2 để băm mật khẩu.

### AI và xử lý tài liệu

- PyMuPDF để đọc CV PDF.
- Sentence Transformers để tạo embedding và so khớp ngữ nghĩa.
- LLM để hỗ trợ trích xuất, chuẩn hóa và giải thích kết quả.
- scikit-learn cho thử nghiệm mở rộng nếu còn thời gian.

## 8. Nền tảng dữ liệu

Các bảng đã được thiết kế:

- `users`: tài khoản, vai trò và trạng thái hoạt động.
- `candidate_profiles`: hồ sơ ứng viên.
- `employer_profiles`: hồ sơ nhà tuyển dụng và doanh nghiệp.
- `jobs`: thông tin việc làm.
- `cvs`: file CV, văn bản đã đọc và trạng thái xử lý.
- `cv_extractions`: kỹ năng, học vấn và kinh nghiệm được trích xuất.
- `job_matches`: điểm phù hợp, kỹ năng khớp, kỹ năng thiếu và lời giải thích.

Các bảng ứng tuyển, việc làm yêu thích và dữ liệu quản trị sẽ được bổ sung khi phát triển chức năng tương ứng.

## 9. Trạng thái hiện tại

### Tuần 1 — Đã hoàn thành

- Khởi tạo Git repository và đồng bộ lên GitHub private repository.
- Tạo cấu trúc `frontend`, `backend` và `docs`.
- React kết nối thành công với API kiểm tra sức khỏe của FastAPI.
- Cấu hình CORS, Tailwind CSS và biến môi trường frontend.
- Kiểm tra frontend bằng lint và production build.
- Viết hướng dẫn chạy local trong README.

### Tuần 2 — Đang thực hiện

- Tạo nhánh `database-auth`.
- Cấu hình SQLite và SQLAlchemy.
- Tạo nền tảng dữ liệu cho ba vai trò.
- Mở rộng dữ liệu cho việc làm, CV, kết quả trích xuất và kết quả so khớp.
- Kiểm tra thành công bảy bảng SQLite.
- Tiếp tục chuẩn bị mã hóa mật khẩu, đăng ký, đăng nhập và phân quyền.

## 10. Phạm vi hiện tại

Ưu tiên hoàn thiện sản phẩm ổn định trên máy local.

Chưa thực hiện:

- Docker.
- CI/CD.
- Kubernetes.
- Cloud hoặc triển khai website online.
- Domain và HTTPS.
- Mobile app.
- Chatbot hoặc chat thời gian thực.
- Gửi email thật.
- Đăng nhập bằng tài khoản bên thứ ba.
- Web scraping.
- Huấn luyện mô hình AI riêng.

## 11. Tiêu chí hoàn thành

Website được xem là hoàn thành khi:

1. Ba vai trò đăng nhập và sử dụng đúng quyền.
2. Ứng viên tải được CV PDF và xem được thông tin đã trích xuất.
3. Nhà tuyển dụng đăng và quản lý được việc làm.
4. Hệ thống chấm điểm và xếp hạng công việc phù hợp với CV.
5. Hệ thống giải thích kết quả và chỉ ra kỹ năng còn thiếu.
6. Ứng viên có thể ứng tuyển và theo dõi trạng thái.
7. Nhà tuyển dụng quản lý được ứng viên đã ứng tuyển.
8. Admin quản lý được tài khoản, doanh nghiệp và việc làm.
9. Các luồng chính hoạt động ổn định trên máy local và giao diện thích ứng với laptop, điện thoại.

## 12. Nguyên tắc phát triển

- Hoàn thiện luồng sản phẩm trước khi tối ưu hoặc huấn luyện AI.
- Không lưu mật khẩu dạng văn bản thuần túy.
- Không đưa file database, CV cá nhân hoặc tệp môi trường chứa bí mật lên GitHub.
- Lưu tên mô hình và điểm số để kết quả AI có thể kiểm tra lại.
- Chia thay đổi thành các commit nhỏ và đồng bộ thường xuyên lên GitHub.
