# Trích xuất thông tin từ CV

Tài liệu mô tả cách hệ thống tách thông tin có cấu trúc từ văn bản CV, giới hạn
của cách làm hiện tại và hướng nâng cấp.

## 1. Vị trí trong quy trình

```
File PDF  →  cv_text.py       →  cvs.extracted_text
             (PyMuPDF đọc chữ)

Văn bản   →  cv_extract.py    →  cv_extractions
             (quy tắc + từ điển)   skills, education, experience,
                                   professional_summary, model_name
```

Việc trích xuất chạy ngay trong request tải CV lên, không chạy nền. Có thể chạy
lại bất kỳ lúc nào bằng `POST /candidate/cv/extraction`.

## 2. Các file liên quan

| File | Vai trò |
|---|---|
| `backend/app/skill_dictionary.py` | Từ điển kỹ năng: tên chuẩn và các cách viết khác |
| `backend/app/cv_extract.py` | Toàn bộ quy tắc trích xuất, hàm chính là `extract_from_text` |
| `backend/app/routers/cvs.py` | Gọi trích xuất khi tải CV lên và khi trích xuất lại |
| `backend/tests/test_cv_extract.py` | Kiểm thử phần quy tắc, không cần database |
| `backend/tests/test_cv_extraction_api.py` | Kiểm thử hai API và các quy tắc nghiệp vụ |

## 3. Cách làm

Phương pháp hiện tại tên là `rule-based-v1`, gồm bốn bước.

**Bước 1 — Chia mục.** Mỗi dòng ngắn được so với danh sách tiêu đề mục thường
gặp bằng cả tiếng Việt lẫn tiếng Anh. Khi so khớp, dấu tiếng Việt được bỏ và chữ
được đưa về chữ thường, nên "HỌC VẤN", "Học vấn" và "HOC VAN" đều nhận ra như
nhau. Phần nằm trước tiêu đề đầu tiên được giữ riêng để đoán tóm tắt.

**Bước 2 — Cắt mục thành từng khối.** Trong mục học vấn và kinh nghiệm, dòng
trống là dấu hiệu kết thúc một mục. CV xuất từ PDF nhiều khi không có dòng trống,
khi đó mỗi dòng chứa khoảng thời gian được xem là bắt đầu một mục mới.

**Bước 3 — Đọc từng khối.** Khoảng thời gian được tìm bằng biểu thức chính quy,
ví dụ `2021 - 2025` hoặc `09/2023 - hiện tại`. Dòng đầu của khối được tách theo
các dấu `|`, `·`, `-`, `,` rồi phân loại bằng từ khóa: có "Đại học", "University"
thì là tên trường; có "Công ty", "TNHH", "Company" thì là tên doanh nghiệp; có
"Thực tập", "Developer", "Analyst" thì là vị trí công việc. Các dòng còn lại trở
thành phần mô tả.

**Bước 4 — Lấy kỹ năng.** Trong mục kỹ năng, các cụm ngăn cách bằng dấu phẩy,
dấu chấm phẩy hoặc dấu đầu dòng đều được nhận, kể cả kỹ năng không có trong từ
điển. Ngoài mục kỹ năng, chỉ những kỹ năng có trong từ điển mới được nhận, để
tránh lấy nhầm từ thông thường. Kỹ năng viết rất ngắn như "C", "R", "Go" chỉ được
nhận khi nằm trong mục kỹ năng.

Tên kỹ năng luôn được đưa về tên chuẩn trong từ điển, ví dụ "reactjs", "React.js"
và "react" đều lưu thành `React`. Điều này giúp bước so khớp với yêu cầu công
việc ở giai đoạn sau làm việc trên cùng một bộ tên.

## 4. Các trường hợp đã xử lý

| Trường hợp | Kết quả |
|---|---|
| CV có `processing_status` là `no_text` | Vẫn tạo bản ghi, các danh sách rỗng, tóm tắt `null` |
| CV tiếng Việt có dấu, không dấu, CV tiếng Anh | Đều nhận được tiêu đề mục và kỹ năng |
| CV không có mục học vấn hoặc kinh nghiệm | Trường tương ứng trả về danh sách rỗng |
| CV không có tiêu đề mục nào | Hệ thống đoán theo từ khóa trong từng khối văn bản |
| CV không có mục tóm tắt | Lấy đoạn giới thiệu ở đầu CV, bỏ qua dòng email và số điện thoại |
| Văn bản lộn xộn, không theo khuôn mẫu | Trả về kết quả rỗng, không báo lỗi |

Kết quả luôn bị giới hạn kích thước: tối đa 60 kỹ năng, 30 mục mỗi loại, mô tả
mỗi mục 1.000 ký tự, tóm tắt 600 ký tự.

## 5. Giới hạn của cách làm hiện tại

- CV trình bày nhiều cột hoặc dạng đồ họa khi đọc ra văn bản thường bị lẫn dòng,
  làm các mục bị cắt sai.
- Kỹ năng nằm ngoài từ điển và ngoài mục kỹ năng sẽ không được nhận.
- Hệ thống không hiểu ngữ nghĩa, chỉ dựa vào từ khóa và vị trí dòng.
- CV dạng ảnh được đọc bằng OCR (`docs/ocr.md`); văn bản OCR có thể sai dấu hoặc
  sai chữ nên kết quả trích xuất kém chính xác hơn CV có lớp văn bản.

## 6. Hướng nâng cấp

Cột `model_name` trong bảng `cv_extractions` lưu tên phương pháp của từng bản
ghi, nên có thể so sánh kết quả giữa các phương pháp trên cùng một CV.

Khi thay phương pháp mới, chỉ cần viết một module có cùng dạng hàm
`extract_from_text(text)` trả về đủ bốn nhóm thông tin và đặt tên phương pháp
mới. Phần API, database và giao diện không phải sửa.

Thứ tự nâng cấp dự kiến:

1. Dùng kết quả của `rule-based-v1` làm dữ liệu gán nhãn ban đầu, sửa lại bằng
   tay để có tập dữ liệu huấn luyện.
2. Thử phương pháp học máy để phân loại đoạn văn bản vào từng mục.
3. Thử LLM để trích xuất và chuẩn hóa, rồi so sánh với hai phương pháp trên.
