# Chức năng và API

Tài liệu này mô tả phần web nền tảng, phần CV, phần trích xuất thông tin từ CV và
phần so khớp ngữ nghĩa kèm đề xuất việc làm, phần phân loại nhóm ngành và phần LLM
sinh lời giải thích cho điểm phù hợp đã hoàn thiện.

## 1. Chức năng theo vai trò

### Khách chưa đăng nhập

- Xem trang chủ.
- Xem danh sách việc làm đang tuyển, tìm kiếm, lọc và phân trang.
- Xem chi tiết một việc làm.
- Đăng ký tài khoản ứng viên hoặc nhà tuyển dụng.

### Ứng viên

- Tạo và cập nhật hồ sơ cá nhân.
- Ứng tuyển vào việc làm đang tuyển.
- Xem danh sách việc làm đã ứng tuyển kèm trạng thái xét duyệt.
- Hủy ứng tuyển và ứng tuyển lại.
- Tải lên CV dạng PDF, xem nội dung văn bản hệ thống đọc được, tải lại file gốc
  và xóa CV.
- Xem thông tin hệ thống trích xuất từ CV: kỹ năng, học vấn, kinh nghiệm và tóm
  tắt; yêu cầu trích xuất lại.
- Xem mức độ phù hợp giữa CV của mình và một tin tuyển dụng, gồm điểm tổng, hai
  điểm thành phần, kỹ năng đã có và kỹ năng còn thiếu; yêu cầu chấm lại.
- Đọc lời giải thích bằng AI cho điểm phù hợp của một tin; yêu cầu viết lại.
- Xem danh sách việc làm phù hợp nhất với CV hiện tại, xếp theo điểm giảm dần;
  yêu cầu làm mới danh sách.

### Nhà tuyển dụng

- Tạo và cập nhật hồ sơ doanh nghiệp.
- Đăng, sửa, tạm dừng và mở lại tin tuyển dụng.
- Xem danh sách ứng viên của từng tin.
- Chuyển trạng thái đơn ứng tuyển.

### Quản trị viên

- Xem số liệu tổng quan toàn hệ thống.
- Xem toàn bộ tài khoản, khóa và mở khóa tài khoản.
- Xem toàn bộ tin tuyển dụng kể cả tin đã tạm dừng, ẩn và hiện lại tin.

## 2. Ma trận phân quyền

| Chức năng | Khách | Ứng viên | Nhà tuyển dụng | Quản trị viên |
|---|:---:|:---:|:---:|:---:|
| Xem việc làm đang tuyển | Có | Có | Có | Có |
| Quản lý hồ sơ ứng viên | Không | Có | Không | Không |
| Quản lý hồ sơ doanh nghiệp | Không | Không | Có | Không |
| Đăng và quản lý tin tuyển dụng | Không | Không | Có | Không |
| Ứng tuyển và hủy ứng tuyển | Không | Có | Không | Không |
| Tải lên và quản lý CV | Không | Có | Không | Không |
| Xem và chạy lại trích xuất thông tin CV | Không | Có | Không | Không |
| Xem điểm phù hợp với tin tuyển dụng | Không | Có | Không | Không |
| Xem lời giải thích bằng AI cho điểm phù hợp | Không | Có | Không | Không |
| Xem danh sách việc làm được đề xuất | Không | Có | Không | Không |
| Xem ứng viên của tin mình đăng | Không | Không | Có | Không |
| Đổi trạng thái đơn ứng tuyển | Không | Không | Có | Không |
| Khóa tài khoản, ẩn tin | Không | Không | Không | Có |

Quy ước mã lỗi:

| Mã | Trường hợp |
|---|---|
| `401` | Chưa đăng nhập hoặc token không hợp lệ, hết hạn |
| `403` | Đã đăng nhập nhưng sai vai trò, hoặc tài khoản bị khóa |
| `404` | Không tìm thấy, kể cả khi dữ liệu thuộc tài khoản khác |
| `409` | Xung đột: chưa có hồ sơ, đã ứng tuyển rồi, tự khóa chính mình |
| `413` | File tải lên vượt quá dung lượng cho phép |
| `422` | Dữ liệu gửi lên không hợp lệ |

Dữ liệu thuộc tài khoản khác luôn trả `404` chứ không phải `403`, để không tiết lộ
rằng bản ghi đó có tồn tại.

## 3. Danh sách API

### Xác thực

| Phương thức | Đường dẫn | Quyền |
|---|---|---|
| `POST` | `/auth/register` | Khách. Chỉ tạo được vai trò ứng viên hoặc nhà tuyển dụng |
| `POST` | `/auth/login` | Khách. Tài khoản bị khóa nhận `403` |
| `GET` | `/auth/me` | Đã đăng nhập |

### Hồ sơ

| Phương thức | Đường dẫn | Quyền |
|---|---|---|
| `GET` | `/candidate/profile` | Ứng viên |
| `PUT` | `/candidate/profile` | Ứng viên |
| `GET` | `/employer/profile` | Nhà tuyển dụng |
| `PUT` | `/employer/profile` | Nhà tuyển dụng |

### Việc làm công khai

| Phương thức | Đường dẫn | Quyền |
|---|---|---|
| `GET` | `/jobs` | Tất cả |
| `GET` | `/jobs/{job_id}` | Tất cả |
| `GET` | `/jobs/filters` | Tất cả |
| `GET` | `/job-options` | Tất cả |

Tham số của `GET /jobs`:

| Tham số | Mặc định | Ý nghĩa |
|---|---|---|
| `q` | rỗng | Từ khóa tìm trong tiêu đề, mô tả, yêu cầu và tên doanh nghiệp |
| `location` | rỗng | Lọc theo địa điểm |
| `employment_type` | rỗng | Lọc theo loại hình |
| `page` | `1` | Trang hiện tại |
| `page_size` | `10` | Số việc làm mỗi trang, tối đa `50` |

Kết quả trả về gồm `items`, `total`, `page`, `page_size` và `total_pages`.

`GET /jobs/filters` chỉ liệt kê các giá trị đang thực sự được dùng bởi tin đang
tuyển. `GET /job-options` trả về toàn bộ danh sách cố định để đổ vào dropdown khi
đăng tin.

### Quản lý tin tuyển dụng

| Phương thức | Đường dẫn | Quyền |
|---|---|---|
| `POST` | `/employer/jobs` | Nhà tuyển dụng |
| `GET` | `/employer/jobs` | Nhà tuyển dụng |
| `GET` | `/employer/jobs/{job_id}` | Nhà tuyển dụng, chỉ tin của mình |
| `PUT` | `/employer/jobs/{job_id}` | Nhà tuyển dụng, chỉ tin của mình |

### Ứng tuyển

| Phương thức | Đường dẫn | Quyền |
|---|---|---|
| `POST` | `/candidate/applications/{job_id}` | Ứng viên |
| `GET` | `/candidate/applications` | Ứng viên |
| `DELETE` | `/candidate/applications/{job_id}` | Ứng viên |
| `GET` | `/employer/jobs/{job_id}/applications` | Nhà tuyển dụng, chỉ tin của mình |
| `PUT` | `/employer/applications/{application_id}/status` | Nhà tuyển dụng, chỉ đơn của mình |

### CV của ứng viên

| Phương thức | Đường dẫn | Quyền |
|---|---|---|
| `POST` | `/candidate/cv` | Ứng viên. Tải lên file PDF, thay thế CV cũ |
| `GET` | `/candidate/cv` | Ứng viên, chỉ CV của mình. Kèm `extracted_text` |
| `GET` | `/candidate/cv/file` | Ứng viên, chỉ CV của mình. Trả về file PDF gốc |
| `DELETE` | `/candidate/cv` | Ứng viên, chỉ CV của mình |
| `GET` | `/candidate/cv/extraction` | Ứng viên, chỉ CV của mình. Kết quả trích xuất mới nhất |
| `POST` | `/candidate/cv/extraction` | Ứng viên, chỉ CV của mình. Trích xuất lại, đè kết quả cũ |
| `GET` | `/candidate/cv/classification` | Ứng viên, chỉ CV của mình. Nhóm ngành đã dự đoán, kèm `is_confident` (độ tin cậy đạt ngưỡng lọc) và `min_confidence` |
| `POST` | `/candidate/cv/classification` | Ứng viên, chỉ CV của mình. Phân loại lại; `422` nếu CV quá ít chữ, `503` nếu mô hình chưa sẵn sàng |

### So khớp và đề xuất việc làm

| Phương thức | Đường dẫn | Quyền |
|---|---|---|
| `GET` | `/candidate/jobs/{job_id}/match` | Ứng viên, chỉ CV của mình. Có kết quả lưu thì trả về ngay |
| `POST` | `/candidate/jobs/{job_id}/match` | Ứng viên, chỉ CV của mình. Chấm lại, đè kết quả cũ |
| `GET` | `/candidate/jobs/{job_id}/match/explanation` | Ứng viên, chỉ CV của mình. Lời giải thích đã lưu, chưa có thì sinh bằng LLM |
| `POST` | `/candidate/jobs/{job_id}/match/explanation` | Ứng viên, chỉ CV của mình. Nhờ LLM viết lại lời giải thích |
| `GET` | `/candidate/job-recommendations` | Ứng viên, chỉ CV của mình. Danh sách việc làm phù hợp |
| `POST` | `/candidate/job-recommendations` | Ứng viên, chỉ CV của mình. Chấm lại các tin đang tuyển sau khi lọc theo nhóm ngành |

Hai API đề xuất trả về theo trang, sắp theo điểm tổng giảm dần:

| Tham số | Mặc định | Ý nghĩa |
|---|---|---|
| `page` | `1` | Trang cần xem, từ 1 |
| `page_size` | `5` | Số tin mỗi trang, tối đa `50` |
| `limit` | – | Tên cũ của `page_size`, vẫn nhận để tương thích |

Giá trị ngoài khoảng cho phép bị từ chối với mã `422`. Kết quả gồm `items`,
`total` (tổng số tin gợi ý: đã chấm, còn đang tuyển, qua bộ lọc nhóm ngành),
`page`, `page_size`, `total_pages` và `industry_filter`. Mở trang vượt quá số
trang trả về danh sách rỗng, không làm hệ thống chấm lại. Trang "CV của tôi"
hiện dòng "Hiển thị x–y / N việc làm" và nút chuyển trang.

### Quản trị

| Phương thức | Đường dẫn | Quyền |
|---|---|---|
| `GET` | `/admin/overview` | Quản trị viên |
| `GET` | `/admin/users` | Quản trị viên |
| `PUT` | `/admin/users/{user_id}/status` | Quản trị viên |
| `GET` | `/admin/jobs` | Quản trị viên |
| `PUT` | `/admin/jobs/{job_id}/status` | Quản trị viên |

## 4. Trạng thái đơn ứng tuyển

| Giá trị | Nhà tuyển dụng thấy | Ứng viên thấy |
|---|---|---|
| `submitted` | Mới nộp | Chờ xem xét |
| `reviewing` | Đang xem xét | Đang được xem xét |
| `accepted` | Đã chấp nhận | Đã được chấp nhận |
| `rejected` | Đã từ chối | Đã bị từ chối |

Đơn mới luôn bắt đầu ở `submitted`. Hủy ứng tuyển xóa đơn khỏi hệ thống, nên khi
ứng tuyển lại trạng thái quay về `submitted`.

## 5. Khả dụng của tin tuyển dụng

Trường `job_availability` trong `GET /candidate/applications`:

| Giá trị | Nguyên nhân |
|---|---|
| `available` | Tin đang nhận hồ sơ |
| `paused` | Nhà tuyển dụng đã tạm dừng tin |
| `unavailable` | Tài khoản nhà tuyển dụng đang bị khóa |

Khi một tài khoản bị khóa, dữ liệu liên quan tạm thời bị ẩn chứ không bị xóa:

- Ứng viên bị khóa biến mất khỏi danh sách ứng viên của nhà tuyển dụng.
- Tin của nhà tuyển dụng bị khóa biến mất khỏi danh sách việc làm công khai,
  trang chi tiết, dropdown lọc, và không nhận hồ sơ mới.

Mở khóa là mọi thứ hiện lại như cũ.

## 6. CV của ứng viên

Mỗi tài khoản ứng viên giữ đúng một CV. Tải lên file mới sẽ xóa bản ghi và file
cũ trước khi lưu file mới.

Ứng viên phải có hồ sơ trước khi tải CV, nếu chưa có thì nhận `409`.

Điều kiện của file tải lên:

| Điều kiện | Xử lý khi vi phạm |
|---|---|
| Phần mở rộng `.pdf` | `422` |
| MIME type `application/pdf` | `422` |
| Nội dung thật sự là PDF, kiểm tra bằng năm byte đầu | `422` |
| Không rỗng | `422` |
| Không quá `CV_MAX_SIZE_MB`, mặc định 5 MB | `413` |
| PDF không đặt mật khẩu | `422` |
| PDF không hỏng, mở được bằng PyMuPDF | `422` |

File được lưu trong thư mục cấu hình bởi `CV_UPLOAD_DIR`, mặc định
`backend/uploads/cvs`. Tên file trên đĩa được sinh ngẫu nhiên, không lấy theo tên
người dùng gửi lên; tên gốc chỉ được lưu trong cột `original_filename` để hiển
thị. Thư mục `uploads/` nằm trong `.gitignore` nên không bao giờ được commit.

Văn bản được PyMuPDF đọc ngay trong request tải lên và lưu vào cột
`extracted_text` của bảng `cvs`.

Trạng thái trong cột `processing_status`:

| Giá trị | Ý nghĩa |
|---|---|
| `completed` | Đọc được lớp văn bản của PDF |
| `completed_ocr` | PDF không có lớp chữ (CV scan), văn bản được đọc bằng OCR |
| `no_text` | PDF mở được nhưng không lấy được chữ, kể cả bằng OCR (chưa cài Tesseract, ảnh quá mờ) |

OCR chỉ chạy lúc tải CV lên. CV đã lưu với trạng thái `no_text` trước khi cài
Tesseract cần được tải lên lại để đọc bằng OCR. Chi tiết xem `docs/ocr.md`.

## 7. Trích xuất thông tin từ CV

Từ văn bản trong cột `extracted_text` của bảng `cvs`, hệ thống tách ra bốn nhóm
thông tin và lưu vào bảng `cv_extractions`. Mỗi CV giữ đúng một bản ghi, cột
`cv_id` là duy nhất.

| Cột | Nội dung |
|---|---|
| `skills` | Danh sách kỹ năng, mỗi kỹ năng là một chuỗi đã chuẩn hóa về tên chung |
| `education` | Danh sách mục học vấn, mỗi mục gồm `institution`, `degree`, `time_period`, `details` |
| `experience` | Danh sách mục kinh nghiệm, mỗi mục gồm `position`, `company`, `time_period`, `details` |
| `professional_summary` | Tóm tắt ngắn, lấy từ mục tóm tắt hoặc mục tiêu nghề nghiệp của CV |
| `model_name` | Tên phương pháp trích xuất, hiện là `rule-based-v1` |

Việc trích xuất chạy ngay trong request tải CV lên, giống bước đọc văn bản. CV
dạng ảnh có `processing_status` là `no_text` vẫn tạo bản ghi nhưng các danh sách
đều rỗng.

Tải lên CV mới hoặc xóa CV thì bản ghi trích xuất cũ bị xóa theo. Gọi
`POST /candidate/cv/extraction` để trích xuất lại, ví dụ sau khi đổi phương pháp.

Cách làm và giới hạn của phương pháp hiện tại xem `docs/cv-extraction.md`.

## 7b. Phân loại nhóm ngành của CV

Mô hình tự huấn luyện đoán CV thuộc ngành nào trong 43 ngành (gom thành các nhóm cha) và lưu vào bảng
`cv_classifications`. Mỗi CV giữ đúng một bản ghi, cột `cv_id` là duy nhất.

| Cột | Nội dung |
|---|---|
| `label` | Mã ngành, ví dụ `INFORMATION-TECHNOLOGY`; tên tiếng Việt do API trả thêm ở trường `label_name` |
| `confidence` | Xác suất của ngành được chọn, từ 0 đến 1 |
| `top_labels` | Năm ngành có xác suất cao nhất (API trả về và giao diện hiện ba ngành đầu), mỗi mục gồm `label` và `confidence` |
| `model_name` | Tên mô hình, ví dụ `embedding-svm-v1` |

Phân loại chạy ngay khi tải CV lên, sau bước trích xuất. Bước này không làm hỏng
việc tải CV: chưa có file mô hình, mô hình lỗi hoặc CV dưới 20 từ thì chỉ đơn
giản là chưa có bản ghi phân loại. Tải CV mới hoặc xóa CV thì bản ghi cũ bị xóa
theo; trích xuất lại không ảnh hưởng vì văn bản CV không đổi.

Cách huấn luyện và kết quả đánh giá xem `docs/industry-classification.md`.

## 8. So khớp ngữ nghĩa và đề xuất việc làm

Hệ thống chấm mức độ phù hợp giữa CV của ứng viên và tin tuyển dụng, lưu vào bảng
`job_matches`. Mỗi cặp CV và tin giữ đúng một bản ghi.

| Cột | Nội dung |
|---|---|
| `semantic_score` | Mức giống nhau về nội dung giữa văn bản CV và văn bản tin, thang 0 đến 100 |
| `skill_score` | Tỉ lệ kỹ năng tin yêu cầu mà CV đã thể hiện, thang 0 đến 100 |
| `overall_score` | Điểm tổng hợp: 80% ngữ nghĩa cộng 20% kỹ năng theo trọng số đã học trong `models/score_weights.json`; không dùng được file này thì lấy 60% và 40%; tin không nêu kỹ năng thì bằng điểm ngữ nghĩa |
| `matched_skills` | Kỹ năng tin yêu cầu và CV đã có |
| `missing_skills` | Kỹ năng tin yêu cầu nhưng CV chưa thể hiện |
| `explanation` | Lời giải thích do LLM viết, rỗng khi chưa sinh hoặc điểm vừa đổi |
| `model_name` | Tên cách tính đã dùng, ví dụ tên mô hình sinh vector |

Điểm được chấm ở ba thời điểm: khi ứng viên tải CV lên thì chấm với toàn bộ tin
đang tuyển để có sẵn danh sách đề xuất (so vector với mọi tin, rồi chỉ chấm đầy
đủ và lưu `MATCH_TOP_K` tin gần nhất, mặc định 200; xem `docs/semantic-matching.md`); khi ứng viên mở một tin
chưa từng chấm; và khi ứng viên bấm chấm lại hoặc làm mới gợi ý.

Chỉ tin đang tuyển của nhà tuyển dụng còn hoạt động mới được chấm và mới hiện
trong danh sách đề xuất, giống điều kiện của phần việc làm công khai. Tin đã tạm
dừng trả về `404`.

Tải CV mới, xóa CV hoặc trích xuất lại đều xóa kết quả cũ, vì điểm gắn với nội
dung CV tại thời điểm chấm.

Trước khi chấm, danh sách tin được lọc theo nhóm ngành của CV nếu mô hình đủ tự
tin. Nhóm ngành của tin lưu ở bảng `job_classifications` (cùng cấu trúc với
`cv_classifications`, thay `cv_id` bằng `job_id`) và bị xóa khi nhà tuyển dụng
sửa tin. Danh sách đề xuất trả thêm trường `industry_filter`:

| Trường | Nội dung |
|---|---|
| `applied` | `true` nếu danh sách chỉ gồm tin thuộc nhóm ngành phù hợp |
| `reason` | `applied`, `no_classification`, `low_confidence`, `model_unavailable` hoặc `too_few_jobs` |
| `labels` | Các ngành của CV dùng để lọc (2 ngành đầu, hoặc các ngành đủ xác suất cộng dồn với CV chưa rõ ngành), gồm `label` và `label_name` |
| `total_jobs`, `kept_jobs` | Số tin đang tuyển được xét và số tin còn lại sau khi lọc |

Cách tính, mô hình đang dùng và giới hạn xem `docs/semantic-matching.md`.

## 8b. Lời giải thích bằng LLM

Khi ứng viên mở trang chi tiết một tin, hệ thống nhờ LLM viết 3 đến 5 câu tiếng
Việt giải thích điểm phù hợp và lưu vào cột `explanation`. LLM chỉ giải thích,
không chấm lại điểm, và chỉ nhận dữ liệu đã ẩn thông tin cá nhân.

API lời giải thích luôn trả `200` với trường `status`:

| Giá trị | Ý nghĩa |
|---|---|
| `ready` | Đã có lời giải thích trong trường `explanation` |
| `unavailable` | Chưa cấu hình `LLM_API_KEY` trong `backend/.env` |
| `failed` | Gọi LLM lỗi hoặc câu trả lời không dùng được; có thể thử lại |

Chấm lại mà điểm hoặc kỹ năng thay đổi thì lời giải thích cũ bị xóa để sinh lại.
Chi tiết xem `docs/llm-explanation.md`.

## 9. Giá trị cố định khi đăng tin

Địa điểm và loại hình không cho nhập tự do. Danh sách nằm ở
`backend/app/job_options.py` và được backend kiểm tra lại, nên giá trị lạ gửi qua
Swagger hay công cụ khác đều bị từ chối với mã `422`.

Địa điểm: Hà Nội, TP. Hồ Chí Minh, Đà Nẵng, Hải Phòng, Cần Thơ, Bình Dương,
Đồng Nai, Khánh Hòa, Bắc Ninh, Thừa Thiên Huế, Làm việc từ xa.

Loại hình: Toàn thời gian, Bán thời gian.

## 10. Quy tắc kiểm tra dữ liệu nhập

| Trường | Quy tắc |
|---|---|
| Email | Đúng định dạng email, không phân biệt hoa thường |
| Mật khẩu | Tối thiểu 8 ký tự |
| Họ và tên, tên doanh nghiệp | Bắt buộc, không được chỉ có khoảng trắng |
| Số điện thoại | Không bắt buộc; nếu nhập thì 8 đến 20 ký tự, chỉ chữ số và `+ - ( ) .` |
| Website | Không bắt buộc; nếu nhập thì phải bắt đầu bằng `http://` hoặc `https://` |
| Tiêu đề, mô tả, yêu cầu của tin | Bắt buộc, không được chỉ có khoảng trắng |
| File CV | Bắt buộc là PDF, không rỗng, tối đa 5 MB. Frontend kiểm tra trước khi gửi, backend kiểm tra lại |

Backend tự cắt khoảng trắng thừa. Trường không bắt buộc mà chỉ chứa khoảng trắng
được lưu thành `null`.
