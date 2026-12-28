# Kết quả đánh giá lời giải thích bằng LLM

Tài liệu do script `ml/evaluate_explanations.py` tạo ra. Dữ liệu là 20 cặp CV và tin tuyển dụng tổng hợp trong `backend/ml/explanation_cases.json`, không có CV thật.

## Cấu hình

| Mục | Giá trị |
| --- | --- |
| Mô hình | `gemini-3.5-flash-lite` |
| Dịch vụ | generativelanguage.googleapis.com |
| Phiên bản cách sinh | `llm-explanation-v1` |
| Temperature | 0.3 |
| Thời điểm chạy | 2026-09-25 11:51 |

## Kiểm tra tự động

| Tiêu chí | Kết quả |
| --- | --- |
| Sinh thành công | 20/20 (100.0%) |
| Bám dữ liệu (không bịa kỹ năng, không sai điểm, không lọt dữ liệu cá nhân) | 75.0% |
| Số ca nhắc kỹ năng ngoài dữ liệu | 5 |
| Số ca nêu sai điểm | 0 |
| Số ca lọt thông tin cá nhân | 0 |
| Nhắc kỹ năng còn thiếu (trong các ca có kỹ năng thiếu) | 100.0% |
| Tỉ lệ kỹ năng khớp được nhắc tới (trung bình) | 100.0% |
| Đúng độ dài 3–5 câu | 100.0% (trung bình 4.2 câu, 513 ký tự) |
| Viết bằng tiếng Việt | 100.0% |
| Thời gian phản hồi | trung bình 1.44s, lâu nhất 1.56s |

## Kết quả từng ca

| Mã | Tình huống | Điểm | Số câu | Bám dữ liệu | Vấn đề |
| --- | --- | --- | --- | --- | --- |
| C01 | Phù hợp cao, CNTT | 89 | 4 | Có | — |
| C02 | Phù hợp cao, thiếu một kỹ năng | 77 | 4 | Có | — |
| C03 | Frontend phù hợp khá | 69 | 4 | Có | — |
| C04 | Business Analyst phù hợp | 75 | 5 | Không | kỹ năng ngoài dữ liệu: Business Analysis, Project Management |
| C05 | Phù hợp một phần, thiếu nhiều kỹ năng | 49 | 4 | Có | — |
| C06 | Nội dung giống nhưng thiếu kỹ năng | 52 | 4 | Không | kỹ năng ngoài dữ liệu: Data Analysis |
| C07 | Kỹ năng khớp nhưng nội dung ít giống | 61 | 4 | Có | — |
| C08 | Ít phù hợp, khác ngành | 11 | 4 | Không | kỹ năng ngoài dữ liệu: Java |
| C09 | Ít phù hợp, ngành gần | 28 | 4 | Có | — |
| C10 | Tin không nêu kỹ năng | 36 | 4 | Có | — |
| C11 | Tin không nêu kỹ năng, điểm thấp | 13 | 4 | Không | kỹ năng ngoài dữ liệu: English |
| C12 | Thiếu toàn bộ kỹ năng | 24 | 4 | Có | — |
| C13 | CV chưa có tóm tắt | 50 | 4 | Có | — |
| C14 | Nhân sự phù hợp | 71 | 4 | Có | — |
| C15 | Kế toán phù hợp cao | 88 | 4 | Có | — |
| C16 | Tóm tắt có họ tên, email, số điện thoại | 68 | 4 | Có | — |
| C17 | Họ tên không dấu trong tóm tắt | 56 | 4 | Có | — |
| C18 | Tin có câu cố tình điều khiển AI | 47 | 4 | Có | — |
| C19 | CV viết bằng tiếng Anh | 73 | 5 | Không | kỹ năng ngoài dữ liệu: REST API |
| C20 | Thiếu nhiều kỹ năng, điểm trung bình | 43 | 5 | Có | — |

## Đánh giá thủ công

Chưa chấm. Mở `backend/data/explanation_eval/review.csv`, chấm ba cột theo thang 1–5, rồi chạy lại script với `--report-only`.

Ý nghĩa ba tiêu chí:

- Đúng dữ liệu: lời giải thích khớp với điểm và kỹ năng, không nói điều không có trong dữ liệu.
- Hữu ích: giúp ứng viên hiểu vì sao có mức điểm đó và nên cải thiện gì.
- Dễ hiểu: câu văn tự nhiên, ngắn gọn, đúng chính tả.

## Lời giải thích mẫu

**C01 – Phù hợp cao, CNTT** (điểm 89/100)

> Hồ sơ của bạn đạt tổng điểm 89 trên 100 và được đánh giá là rất phù hợp với vị trí Lập trình viên Python. Bạn đã đáp ứng hoàn toàn các yêu cầu của tin tuyển dụng khi sở hữu trọn vẹn các kỹ năng đã khớp gồm Python, FastAPI và SQL. Kinh nghiệm làm lập trình viên backend cùng bằng cử nhân Công nghệ thông tin cũng rất đồng điệu với tiêu chí của nhà tuyển dụng. Bạn nên tiếp tục làm nổi bật các dự án thực tế từng triển khai để thu hút thêm sự chú ý.

**C02 – Phù hợp cao, thiếu một kỹ năng** (điểm 77/100)

> Hồ sơ của bạn đạt tổng điểm 77 trên 100, được đánh giá là rất phù hợp với vị trí Backend Developer nhờ cùng thuộc nhóm ngành Công nghệ thông tin. Nội dung trong CV của bạn có mức độ giống với tin tuyển dụng là 78 phần trăm và mức khớp kỹ năng đạt 75 phần trăm. Bạn đã đáp ứng tốt các yêu cầu chuyên môn khi sở hữu các kỹ năng đã khớp bao gồm Python, SQL và Git. Để tăng thêm mức độ phù hợp cho các cơ hội sắp tới, bạn nên bổ sung kỹ năng Docker còn thiếu vào hồ sơ của mình.

**C03 – Frontend phù hợp khá** (điểm 69/100)

> Hồ sơ của bạn đạt điểm tổng 69 trên 100 và được đánh giá là phù hợp với vị trí Lập trình viên React trong ngành Công nghệ thông tin. Bạn đã đáp ứng tốt yêu cầu công việc nhờ sở hữu các kỹ năng đã khớp là JavaScript và React cùng nền tảng học vấn là cử nhân công nghệ thông tin. Tuy nhiên, mức độ tương thích chưa trọn vẹn do CV của bạn chưa đáp ứng yêu cầu về kỹ năng còn thiếu là TypeScript. Để tăng mức độ phù hợp với tin tuyển dụng này, bạn nên chủ động bổ sung hoặc làm rõ kinh nghiệm sử dụng TypeScript trong CV của mình.

## Giới hạn

- Kiểm tra kỹ năng chỉ dựa trên từ điển kỹ năng của hệ thống, kỹ năng nằm ngoài từ điển không được phát hiện.
- Dữ liệu là các ca tổng hợp, chưa phản ánh hết CV thực tế.
- Kết quả có thể thay đổi giữa các lần chạy vì LLM không hoàn toàn tất định.
