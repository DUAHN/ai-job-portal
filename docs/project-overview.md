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
3. Bộ quy tắc và từ điển kỹ năng trích xuất kỹ năng, học vấn và kinh nghiệm.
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
- LLM để viết lời giải thích kết quả.
- scikit-learn để huấn luyện mô hình phân loại ngành của CV và nhóm nghề của tin.

## 8. Nền tảng dữ liệu

Các bảng đã được thiết kế:

- `users`: tài khoản, vai trò và trạng thái hoạt động.
- `candidate_profiles`: hồ sơ ứng viên.
- `employer_profiles`: hồ sơ nhà tuyển dụng và doanh nghiệp.
- `jobs`: thông tin việc làm.
- `cvs`: file CV, văn bản đã đọc và trạng thái xử lý.
- `cv_extractions`: kỹ năng, học vấn và kinh nghiệm được trích xuất.
- `cv_classifications`: nhóm ngành của CV do mô hình phân loại dự đoán.
- `job_classifications`: nhóm ngành của tin tuyển dụng, dùng để lọc trước khi chấm điểm.
- `job_embeddings`: vector ngữ nghĩa của tin tuyển dụng, sinh một lần rồi dùng lại khi chấm điểm.
- `job_skill_sets`: kỹ năng của tin tuyển dụng, đọc một lần rồi dùng lại khi chấm điểm.
- `job_matches`: điểm phù hợp, kỹ năng khớp, kỹ năng thiếu và lời giải thích.

- `job_applications`: đơn ứng tuyển của ứng viên và trạng thái xét duyệt.

Bảng `cvs` đã được sử dụng từ giai đoạn CV, bảng `cv_extractions` từ giai đoạn
trích xuất thông tin, bảng `job_matches` từ giai đoạn so khớp ngữ nghĩa, hai bảng
`cv_classifications` và `job_classifications` từ giai đoạn phân loại nhóm ngành. Toàn bộ
bảng trong mô hình dữ liệu hiện đều đã được sử dụng.

## 9. Phạm vi hiện tại

Ưu tiên hoàn thiện sản phẩm ổn định trên máy local.

Phần web nền tảng đã hoàn thiện: xác thực và phân quyền ba vai trò, hồ sơ ứng
viên và doanh nghiệp, quản lý tin tuyển dụng, tìm kiếm và lọc việc làm, ứng
tuyển và duyệt ứng viên, trang quản trị. Chi tiết xem `docs/features-and-api.md`.

Phần CV đã hoàn thiện: ứng viên tải lên file PDF, hệ thống kiểm tra file, lưu vào
thư mục local, đọc văn bản bằng PyMuPDF và lưu vào bảng `cvs`. Mỗi ứng viên giữ
một CV, xem được nội dung đã đọc, tải lại file gốc và xóa CV. Chi tiết xem
`docs/features-and-api.md`.

Phần trích xuất thông tin đã hoàn thiện: từ văn bản trong bảng `cvs`, hệ thống
tách kỹ năng, học vấn, kinh nghiệm và tóm tắt vào bảng `cv_extractions` bằng
phương pháp dựa trên quy tắc kết hợp từ điển kỹ năng, tên phương pháp được lưu
trong cột `model_name`. Ứng viên xem được kết quả và yêu cầu trích xuất lại. Chi
tiết xem `docs/cv-extraction.md`.

Phần so khớp ngữ nghĩa đã hoàn thiện: hệ thống sinh vector cho văn bản CV và văn
bản tin tuyển dụng bằng Sentence Transformers, tính điểm ngữ nghĩa, điểm kỹ năng
và điểm tổng hợp, ghi vào bảng `job_matches` kèm tên cách tính. Ứng viên xem được
điểm phù hợp của từng tin và danh sách việc làm được đề xuất theo CV hiện tại.
Chi tiết xem `docs/semantic-matching.md`.

Phần phân loại nhóm ngành đã hoàn thiện: mô hình tự huấn luyện trên bộ Resume
Dataset công khai (Sentence Transformers làm đầu vào, Logistic Regression hoặc
SVM làm bộ phân loại), dự đoán nhóm ngành khi tải CV lên, lưu vào bảng
`cv_classifications` và dùng để lọc trước tin tuyển dụng khi đề xuất việc làm.
Nhóm nghề của tin tuyển dụng được đoán bằng một mô hình riêng học từ bộ VietJobs
(16 nhóm nghề), rồi ánh xạ sang ngành của CV khi lọc. Chi tiết xem
`docs/industry-classification.md`.

Phần lời giải thích bằng LLM đã hoàn thiện: khi ứng viên mở một tin, hệ thống gửi
điểm số, kỹ năng khớp và còn thiếu, nhóm ngành, tóm tắt CV đã ẩn thông tin cá nhân
cùng yêu cầu của tin cho LLM (mặc định Google Gemini qua API), nhận về 3 đến 5 câu
tiếng Việt và lưu vào cột `explanation` của bảng `job_matches`. LLM chỉ giải
thích, không chấm lại điểm. Chất lượng lời giải thích được đánh giá tự động và
thủ công trên 20 ca tổng hợp. Chi tiết xem `docs/llm-explanation.md`.

Phần OCR đã hoàn thiện: CV dạng ảnh (PDF không có lớp văn bản) được PyMuPDF
chuyển từng trang thành ảnh và đọc bằng Tesseract với tiếng Việt và tiếng Anh,
lưu với trạng thái `completed_ocr`. Máy chưa cài Tesseract thì CV vẫn được lưu
với trạng thái `no_text` như trước. Chi tiết xem `docs/ocr.md`.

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

## 10. Tiêu chí hoàn thành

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

## 11. Nguyên tắc phát triển

- Hoàn thiện luồng sản phẩm trước khi tối ưu hoặc huấn luyện AI.
- Không lưu mật khẩu dạng văn bản thuần túy.
- Không đưa file database, CV cá nhân hoặc tệp môi trường chứa bí mật lên GitHub.
- Lưu tên mô hình và điểm số để kết quả AI có thể kiểm tra lại.
- Chia thay đổi thành các commit nhỏ và đồng bộ thường xuyên lên GitHub.
