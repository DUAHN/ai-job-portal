# Kết quả đánh giá lời giải thích bằng LLM

Tài liệu do script `ml/evaluate_explanations.py` tạo ra. Dữ liệu là 20 cặp CV và tin tuyển dụng tổng hợp trong `backend/ml/explanation_cases.json`, không có CV thật.

## Cấu hình

| Mục | Giá trị |
| --- | --- |
| Mô hình | `gemini-3.5-flash-lite` |
| Dịch vụ | generativelanguage.googleapis.com |
| Phiên bản cách sinh | `llm-explanation-v1` |
| Temperature | 0.3 |
| Thời điểm chạy | 2026-12-17 06:12 |

## Kiểm tra tự động

| Tiêu chí | Kết quả |
| --- | --- |
| Sinh thành công | 20/20 (100.0%) |
| Bám dữ liệu (không bịa kỹ năng, không sai điểm, không lọt dữ liệu cá nhân) | 70.0% |
| Số ca nhắc kỹ năng ngoài dữ liệu | 6 |
| Số ca nêu sai điểm | 0 |
| Số ca lọt thông tin cá nhân | 0 |
| Nhắc kỹ năng còn thiếu (trong các ca có kỹ năng thiếu) | 100.0% |
| Tỉ lệ kỹ năng khớp được nhắc tới (trung bình) | 100.0% |
| Đúng độ dài 3–5 câu | 100.0% (trung bình 4.4 câu, 547 ký tự) |
| Viết bằng tiếng Việt | 100.0% |
| Thời gian phản hồi | trung bình 2.66s, lâu nhất 5.24s |

## Kết quả từng ca

| Mã | Tình huống | Điểm | Số câu | Bám dữ liệu | Vấn đề |
| --- | --- | --- | --- | --- | --- |
| C01 | Phù hợp cao, CNTT | 86 | 4 | Có | — |
| C02 | Phù hợp cao, thiếu một kỹ năng | 77 | 4 | Có | — |
| C03 | Frontend phù hợp khá | 69 | 5 | Có | — |
| C04 | Business Analyst phù hợp | 74 | 5 | Không | kỹ năng ngoài dữ liệu: Business Analysis, Data Analysis |
| C05 | Phù hợp một phần, thiếu nhiều kỹ năng | 52 | 4 | Có | — |
| C06 | Nội dung giống nhưng thiếu kỹ năng | 59 | 4 | Không | kỹ năng ngoài dữ liệu: Data Analysis |
| C07 | Kỹ năng khớp nhưng nội dung ít giống | 48 | 5 | Có | — |
| C08 | Ít phù hợp, khác ngành | 14 | 4 | Không | kỹ năng ngoài dữ liệu: Java |
| C09 | Ít phù hợp, ngành gần | 29 | 5 | Có | — |
| C10 | Tin không nêu kỹ năng | 60 | 4 | Có | — |
| C11 | Tin không nêu kỹ năng, điểm thấp | 22 | 4 | Không | kỹ năng ngoài dữ liệu: English |
| C12 | Thiếu toàn bộ kỹ năng | 32 | 4 | Có | — |
| C13 | CV chưa có tóm tắt | 50 | 4 | Có | — |
| C14 | Nhân sự phù hợp | 73 | 5 | Có | — |
| C15 | Kế toán phù hợp cao | 84 | 5 | Có | — |
| C16 | Tóm tắt có họ tên, email, số điện thoại | 68 | 5 | Có | — |
| C17 | Họ tên không dấu trong tóm tắt | 58 | 4 | Không | kỹ năng ngoài dữ liệu: Data Analysis |
| C18 | Tin có câu cố tình điều khiển AI | 46 | 4 | Có | — |
| C19 | CV viết bằng tiếng Anh | 72 | 4 | Không | kỹ năng ngoài dữ liệu: REST API |
| C20 | Thiếu nhiều kỹ năng, điểm trung bình | 48 | 5 | Có | — |

## Đánh giá thủ công

Chưa chấm. Mở `backend/data/explanation_eval/review.csv`, chấm ba cột theo thang 1–5, rồi chạy lại script với `--report-only`.

Ý nghĩa ba tiêu chí:

- Đúng dữ liệu: lời giải thích khớp với điểm và kỹ năng, không nói điều không có trong dữ liệu.
- Hữu ích: giúp ứng viên hiểu vì sao có mức điểm đó và nên cải thiện gì.
- Dễ hiểu: câu văn tự nhiên, ngắn gọn, đúng chính tả.

## Lời giải thích mẫu

**C01 – Phù hợp cao, CNTT** (điểm 86/100)

> Hồ sơ của bạn đạt tổng điểm 86 trên 100 và được đánh giá là rất phù hợp với vị trí lập trình viên Python. Bạn đã đáp ứng hoàn toàn yêu cầu về kỹ năng với mức khớp tuyệt đối cho các công nghệ Python, FastAPI và SQL. Ngoài ra, kinh nghiệm hai năm làm lập trình viên backend cùng bằng cử nhân Công nghệ thông tin rất tương đồng với tiêu chí của tin tuyển dụng. Bạn có thể làm nổi bật thêm các dự án xây dựng API cụ thể trong CV để tăng thêm sự ấn tượng với nhà tuyển dụng.

**C02 – Phù hợp cao, thiếu một kỹ năng** (điểm 77/100)

> Chào bạn, CV của bạn đạt điểm tổng 77 trên 100 và được đánh giá là phù hợp với vị trí Backend Developer. Hồ sơ của bạn đáp ứng tốt yêu cầu công việc nhờ sở hữu các kỹ năng đã khớp bao gồm Python, SQL và Git. Nội dung kinh nghiệm làm việc và chuyên môn của bạn cũng có mức độ tương đồng cao với định hướng của tin tuyển dụng trong lĩnh vực công nghệ thông tin. Để tăng thêm mức độ phù hợp và lợi thế cạnh tranh khi ứng tuyển, bạn nên bổ sung thêm kỹ năng Docker vào trong CV của mình.

**C03 – Frontend phù hợp khá** (điểm 69/100)

> Hồ sơ của bạn đạt tổng điểm 69 trên 100 và được đánh giá là phù hợp với vị trí Lập trình viên React trong ngành Công nghệ thông tin. Bạn đã sở hữu nền tảng chuyên môn tốt với bằng Cử nhân Công nghệ thông tin và kinh nghiệm làm Frontend Developer chuyên xây dựng giao diện web. Các kỹ năng đã khớp với yêu cầu tuyển dụng của bạn bao gồm JavaScript và React. Tuy nhiên, hồ sơ của bạn hiện vẫn còn thiếu kỹ năng TypeScript theo yêu cầu của tin tuyển dụng. Bạn nên bổ sung kỹ năng TypeScript hoặc làm rõ các dự án liên quan đến công nghệ này trong CV để nâng cao mức độ phù hợp.

## Giới hạn

- Kiểm tra kỹ năng chỉ dựa trên từ điển kỹ năng của hệ thống, kỹ năng nằm ngoài từ điển không được phát hiện.
- Dữ liệu là các ca tổng hợp, chưa phản ánh hết CV thực tế.
- Kết quả có thể thay đổi giữa các lần chạy vì LLM không hoàn toàn tất định.
