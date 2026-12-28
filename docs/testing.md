# Kiểm thử tự động

## Cách chạy

Backend, tại thư mục `backend`:

```powershell
.venv\Scripts\python.exe -m pytest -q
```

Frontend, tại thư mục `frontend`:

```powershell
npm.cmd run lint
npm.cmd run build
```

Toàn bộ 595 kiểm thử backend phải pass, lint không báo lỗi và build thành công
trước khi commit.

## Cách tổ chức

Mỗi kiểm thử chạy trên một database SQLite riêng nằm trong bộ nhớ, được tạo mới
và xóa đi sau mỗi lần chạy. Database thật `backend/job_portal.db` không bị đụng
tới.

Kiểm thử không tải mô hình ngôn ngữ: `conftest.py` đặt biến môi trường
`MATCH_USE_EMBEDDING_MODEL=0` trước khi nạp ứng dụng, nên phần so khớp chạy bằng
cách tính dự phòng `tfidf-cosine-v1`. Nhờ vậy kiểm thử chạy nhanh và không cần
mạng.

Kiểm thử cũng không gọi LLM thật: `conftest.py` đặt `LLM_ENABLED=0`, và fixture
`block_real_llm` thay hàm gửi yêu cầu bằng hàm báo lỗi, nên test nào lỡ gọi mạng
sẽ thất bại ngay. Test cần LLM dùng `tests/llm_fakes.py`.

File CV trong kiểm thử cũng vậy: fixture `cv_upload_dir` trong `conftest.py` tự
động trỏ thư mục lưu CV sang thư mục tạm của pytest, nên không kiểm thử nào ghi
vào `backend/uploads/`.

| File | Nội dung |
|---|---|
| `tests/conftest.py` | Fixture `client` và `session_factory` dùng chung, pytest tự nạp |
| `tests/industry_fakes.py` | Hàm sinh vector giả và mô hình phân loại ngành nhỏ dùng trong kiểm thử |
| `tests/llm_fakes.py` | LLM giả: bật cấu hình giả, ghi lại nội dung đã gửi và trả câu trả lời định sẵn |
| `tests/helpers.py` | Các hàm dựng dữ liệu: tạo tài khoản, hồ sơ, tin tuyển dụng, đơn ứng tuyển, và tạo file PDF giả |

## Phạm vi

| File | Số lượng | Nội dung |
|---|---:|---|
| `test_auth.py` | 1 | Luồng tích hợp xuyên suốt: đăng ký, đăng nhập, hồ sơ hai vai trò, đăng tin, ứng tuyển, hủy ứng tuyển |
| `test_dependencies.py` | 4 | Dependency kiểm tra vai trò cho phép và từ chối đúng |
| `test_security.py` | 8 | API cần đăng nhập trả `401`; token dị dạng, hết hạn, ký bằng khóa khác, trỏ tới tài khoản không tồn tại đều bị từ chối; mật khẩu không lọt ra response; email không phân biệt hoa thường |
| `test_permissions.py` | 9 | Hai vai trò không dùng được API của nhau; nhà tuyển dụng không đọc, sửa được tin và ứng viên của doanh nghiệp khác; ứng viên chỉ thấy và hủy được đơn của mình; chưa có hồ sơ thì không ứng tuyển, không đăng tin; không ứng tuyển trùng hoặc vào tin đã tạm dừng |
| `test_public_jobs.py` | 12 | Tìm kiếm theo tiêu đề, mô tả, yêu cầu, tên doanh nghiệp; lọc đơn và lọc kết hợp; phân trang không trùng dữ liệu; tin tạm dừng bị loại khỏi kết quả và dropdown; tham số phân trang sai; danh sách giá trị cố định và việc từ chối giá trị lạ |
| `test_application_status.py` | 7 | Trạng thái mặc định; chuyển qua đủ bốn trạng thái và cả hai bên đều thấy đúng; doanh nghiệp khác bị chặn; ứng viên bị chặn; giá trị lạ bị từ chối; đơn không tồn tại; trạng thái reset khi ứng tuyển lại |
| `test_admin.py` | 12 | Đăng ký công khai không tạo được admin; hai vai trò kia bị chặn khỏi mọi API quản trị; số liệu tổng quan; khóa tài khoản khiến đăng nhập bị từ chối; admin không tự khóa mình; ẩn và hiện lại tin; dữ liệu của tài khoản bị khóa bị ẩn rồi hiện lại đúng |
| `test_cv_storage.py` | 11 | Kiểm tra phần mở rộng, MIME type, dung lượng, năm byte đầu của file PDF; tên file lưu trên đĩa là chuỗi ngẫu nhiên; tên gốc bị cắt bỏ đường dẫn; ghi, đọc và xóa file |
| `test_cv_text.py` | 9 | PDF có chữ đọc được; PDF không có chữ; PDF đặt mật khẩu; PDF hỏng; file không phải PDF; file rỗng; ghép văn bản nhiều trang; chuẩn hóa và giới hạn độ dài văn bản |
| `test_cv_api.py` | 19 | Tải lên và đọc được nội dung; PDF ảnh lưu với trạng thái `no_text`; file mới thay thế file cũ trên đĩa; chưa có hồ sơ; sai vai trò; chưa đăng nhập; sai đuôi file, sai MIME, đổi đuôi, file rỗng, quá dung lượng, PDF mật khẩu, PDF hỏng; chỉ xem được CV của mình; tải lại đúng file gốc; xóa CV kèm file |
| `test_cv_ocr.py` | 22 | PDF có chữ không gọi OCR; PDF ảnh đọc bằng OCR ra `completed_ocr` và được chuẩn hóa; OCR không ra chữ, lỗi hoặc bị tắt thì giữ `no_text`; ngôn ngữ mặc định là `vie`; tách danh sách ngôn ngữ; thiếu file dữ liệu của một ngôn ngữ bị phát hiện; dùng đường dẫn khai báo trong cấu hình; tìm `tesseract.exe` cạnh thư mục `tessdata`; không có chương trình hoặc dữ liệu thì OCR không dùng được; lưu và xóa kết quả tìm Tesseract; chỉ đọc tối đa 5 trang; gửi ảnh PNG; bỏ qua trang lỗi; bỏ kết quả quá ngắn; gọi `tesseract` đúng ngôn ngữ, chế độ bố cục, thư mục dữ liệu; ba test dùng Tesseract thật (tự bỏ qua nếu máy chưa cài): đọc PDF ảnh, tải CV scan qua API ra đúng kỹ năng, chữ tiếng Việt không bị dính từ và mục kỹ năng được nhận ra |
| `test_ocr_eval.py` | 24 | Levenshtein khớp cách tính thông thường; CER, bỏ qua ký tự cách không ngắt và gạch mềm do PDF sinh ra; CER bỏ dấu, WER; so kỹ năng giữ và kỹ năng thừa; vẽ CV `.txt` thành PDF, cắt theo số trang, xuống dòng; PDF ảnh không có lớp chữ ở cả hai điều kiện; ảnh scan lặp lại được; đánh mã thay cho tên file; bỏ CV không có lớp chữ; OCR giả đọc đúng cho lỗi bằng 0; báo cáo không chứa nội dung CV; lưu PDF ảnh khi được yêu cầu; dừng khi OCR chưa dùng được hoặc thiếu file nhãn |
| `test_cv_extract.py` | 24 | Văn bản rỗng và `None`; CV tiếng Việt và tiếng Anh; kỹ năng trong mục kỹ năng và trong toàn văn bản; không trùng lặp; học vấn, kinh nghiệm và khoảng thời gian; CV không có tiêu đề mục; CV không dấu; CV thiếu mục kinh nghiệm; văn bản lộn xộn; nhiều mục kinh nghiệm; giới hạn độ dài tóm tắt; kiểu dữ liệu lưu được vào cột JSON |
| `test_cv_extraction_api.py` | 16 | Tải CV lên là có kết quả trích xuất; kết quả gắn đúng CV hiện tại; học vấn, kinh nghiệm, tóm tắt; CV `no_text` cho kết quả rỗng; trích xuất lại không tạo thêm bản ghi; CV cũ chưa trích xuất; tải CV mới và xóa CV thì kết quả cũ bị thay thế hoặc xóa theo; chưa có CV, chưa có hồ sơ; chỉ xem được kết quả của mình; sai vai trò; chưa đăng nhập; tài khoản bị khóa |
| `test_embedding.py` | 9 | Tên cách tính khi tắt mô hình; văn bản giống hệt nhau cho điểm cao; văn bản liên quan hơn văn bản không liên quan; điểm luôn trong khoảng 0 đến 1; văn bản rỗng và `None`; danh sách rỗng; giữ đúng thứ tự và số lượng kết quả; không phân biệt hoa thường và dấu tiếng Việt; văn bản quá dài |
| `test_job_skills.py` | 9 | Đọc kỹ năng từ phần yêu cầu và phần mô tả; không trả về kỹ năng trùng; tin không nêu công nghệ; văn bản rỗng và `None`; chỉ nhận kỹ năng có trong từ điển; giới hạn số kỹ năng; ghép các phần của tin thành một chuỗi |
| `test_matching.py` | 14 | Kết quả có đủ các trường; điểm trong khoảng 0 đến 100; tin đúng ngành cao điểm hơn tin khác ngành; kỹ năng khớp và còn thiếu; khớp đủ và không khớp kỹ năng nào; tin không nêu công nghệ; CV chưa trích xuất; CV không có chữ; chấm nhiều tin cùng lúc cho kết quả như chấm từng tin; danh sách tin rỗng; kỹ năng viết hoa thường khác nhau |
| `test_job_embeddings.py` | 18 | Không có mô hình embedding thì không dùng bảng vector và chấm như cũ; tên cấu hình gồm cách chia đoạn; vector sinh một lần rồi dùng lại; vector lưu khớp cách chia đoạn; vector của mô hình khác được tính lại; sinh theo từng lô; điểm là cosine của vector đã lưu; văn bản rỗng; mô hình lỗi trả `None`; tải CV dùng vector đã lưu; CV thứ hai không sinh lại vector của tin; sửa tin xóa vector; điểm một tin khớp điểm trong danh sách; `matching.py` nhận điểm tính sẵn và từ chối sai số phần tử; script sinh sẵn vector và dừng khi không có mô hình |
| `test_match_top_k.py` | 10 | `MATCH_TOP_K` mặc định 200; lấy mọi tin đang tuyển; chỉ K tin giống CV nhất được chấm; tin cũ nhất vẫn được chọn nếu giống nhất; có mô hình thì không giới hạn 100 tin mới nhất; không có mô hình thì chấm tin mới nhất như cũ; điểm của tin được chọn giống khi chấm toàn bộ; bằng điểm thì tin mới hơn đứng trước; danh sách gợi ý gồm đúng K tin, xếp theo điểm; làm mới không tạo trùng |
| `test_job_skill_cache.py` | 11 | Kỹ năng đọc một lần rồi lưu, bằng kết quả đọc trực tiếp; lần sau dùng lại không đọc văn bản; tin mới chỉ đọc tin mới; từ điển đổi thì đọc lại, mã băm từ điển đổi theo nội dung; tin không có kỹ năng lưu danh sách rỗng và không đọc lại; sửa tin xóa kỹ năng đã lưu; chấm điểm qua API dùng kỹ năng đã lưu; `matching.py` nhận danh sách kỹ năng tính sẵn và từ chối sai số phần tử |
| `test_score_weights.py` | 26 | Không có file thì dùng 60/40; trọng số học được chỉ dùng khi trùng mô hình embedding và cách chia đoạn; tắt bằng cấu hình; file hỏng, sai phiên bản, tổng khác 1 thì dùng mặc định; điểm tổng theo trọng số, tin không nêu kỹ năng không dùng trọng số, điểm tính bằng cách khác giữ 60/40; script học: lưới trọng số, chia CV thành hai nửa rời nhau lặp lại được, công thức điểm tổng, học được trọng số thấp khi kỹ năng có ích, giữ mặc định khi chênh lệch chưa đủ, hòa thì chọn gần mặc định, không chọn trọng số vượt mức trần, dừng khi quá ít CV, file ghi ra app đọc lại được, báo cáo |
| `test_semantic_comparison.py` | 20 | Điểm tổng theo đúng công thức của `matching.py`; đọc kỹ năng của CV và tin; ngưỡng tương đương giữ tỉ lệ cặp đạt ngưỡng, không xác định khi chưa ai đạt; giữ mô tả và yêu cầu của tin; báo cáo có phần điểm tổng; AUC tính điểm bằng nhau là một nửa; P@10 và MRR; chia mức điểm như giao diện; ma trận điểm cắt về 0 đến 100; bỏ CV không có tin cùng ngành; nhận xét theo AUC và điểm trung bình; lấy mẫu lặp lại được; chỉ lấy tin phần kiểm thử và bỏ nhóm nghề không có ngành CV; thêm nhóm CV tiếng Việt khi có; chạy toàn bộ script, báo cáo không chứa nội dung CV; dừng khi thiếu mô hình embedding, dữ liệu ResumeAtlas hoặc VietJobs |
| `test_job_match_api.py` | 16 | Trả về đủ các trường; kỹ năng khớp và còn thiếu; kết quả được lưu và dùng lại; chấm lại không tạo thêm bản ghi; chưa có CV, chưa có hồ sơ; tin không tồn tại, tin tạm dừng, doanh nghiệp bị khóa; CV không có chữ; sai vai trò; chưa đăng nhập; mỗi ứng viên chỉ thấy kết quả của CV mình; tải CV mới, xóa CV và trích xuất lại thì kết quả cũ bị thay hoặc xóa |
| `test_job_recommendation_api.py` | 19 | Tải CV lên là có ngay danh sách gợi ý; tin đúng ngành đứng đầu; mỗi gợi ý đủ thông tin hiển thị; giới hạn số lượng và giá trị `limit` sai; tin đăng sau được chấm bổ sung; tin tạm dừng và doanh nghiệp bị khóa không hiện; chạy lại không tạo thêm bản ghi; tải CV mới thì gợi ý được chấm lại; chưa có CV, chưa có hồ sơ; không có tin nào; sai vai trò; chưa đăng nhập; phân trang: tổng là tổng số tin gợi ý, các trang không trùng tin và giữ thứ tự điểm, trang vượt quá trả rỗng, mặc định 5 tin mỗi trang, tham số sai bị từ chối, làm mới gợi ý trả đúng trang |
| `test_industry_data.py` | 46 | 43 nhãn ngành, tên tiếng Việt và nhóm cha (mỗi nhãn đúng một nhóm, mở rộng nhãn theo nhóm); chuẩn hóa nhãn; làm sạch văn bản bỏ email, link, số điện thoại nhưng giữ khoảng năm; đọc file ResumeAtlas kể cả ô rất dài và sai cột; loại nhãn lạ, CV quá ngắn, CV trùng, gần trùng và bị gán nhiều nhãn; tải file về qua script (ghi qua file tạm, bỏ qua nếu đã có, từ chối file sai cột, báo lỗi mạng); đổi nhãn CV tiếng Việt cũ sang nhãn mới có sao lưu; chia tập giữ tỉ lệ ngành, không chồng lấn, lặp lại được; ghi và đọc lại file; tập CV tiếng Việt từ PDF và TXT, không lộ tên file, báo đúng dòng lỗi; script chuẩn bị dữ liệu chạy trọn vẹn trên thư mục tạm |
| `test_industry_training.py` | 20 | Chia CV thành đoạn và giới hạn số đoạn; trung bình và chuẩn hóa vector; sinh vector giữ đúng thứ tự, gửi một lần cho mô hình, trả `None` khi mô hình lỗi; chế độ dự phòng không có mô hình embedding; số phần kiểm định chéo; top-k accuracy; cả bốn cấu hình học được và đánh giá đủ 43 ngành; liệt kê cặp nhầm lẫn; bảng ngưỡng độ tin cậy; chỉ chọn cấu hình embedding; viết tắt nhãn; script huấn luyện khi thiếu dữ liệu, khi đủ dữ liệu (lưu mô hình, dự đoán lại được, tài liệu không chứa nội dung CV, dùng lại vector đã lưu) và khi không có mô hình embedding |
| `test_cv_classification.py` | 26 | Trả về `is_confident` theo đúng ngưỡng lọc; lời giải thích không nêu ngành khi độ tin cậy thấp; Dự đoán ngành, độ tin cậy và các ngành cao nhất (API trả về ba); giữ thứ tự và bỏ qua CV quá ngắn; tắt bằng cấu hình; thiếu file, file hỏng, file khác phiên bản, khác mô hình embedding hoặc cách chia đoạn; không có mô hình embedding; mô hình embedding lỗi; tải CV lên là có nhóm ngành; tải CV mới thay kết quả; xóa CV xóa kết quả; phân loại lại không tạo thêm bản ghi; trích xuất lại giữ kết quả; không có mô hình vẫn tải CV được; lỗi phân loại không làm hỏng việc tải CV; CV không có chữ; chưa có CV, chưa có hồ sơ; sai vai trò; chưa đăng nhập; mỗi ứng viên chỉ thấy kết quả của mình |
| `test_job_classification_eval.py` | 30 | Ánh xạ đủ 16 nhóm nghề VietJobs, kể cả tên có dấu, dấu cách, ký tự `&`; khớp nguyên từ; nhóm lạ hoặc trống; mọi ngành chấp nhận đều là nhãn của mô hình; ba nhóm không đánh giá; đọc CSV và báo thiếu cột; tìm file trong thư mục; đếm nhóm và nhóm lạ; lấy mẫu phân tầng lặp lại được; tính top-1, top-2, tỉ lệ đạt ngưỡng với bộ phân loại giả; văn bản gửi đi giống cách hệ thống ghép tin; viết báo cáo; dừng khi thiếu dữ liệu hoặc mô hình |
| `test_job_classifier_training.py` | 12 | Gán nhóm nghề, làm sạch, bỏ tin ngắn, tin trùng, nhóm lạ; lấy mẫu mỗi nhóm lặp lại được; hai nhãn cao nhất; tập ngành từ nhóm nghề và trường hợp luôn giữ; tính giữ đúng, loại đúng, tỉ lệ luôn giữ; tập ngành của cách lọc cũ và mới; chạy toàn bộ script với dữ liệu và vector giả: lưu mô hình, viết báo cáo, so sánh khi có mô hình CV, chỉ chạy TF-IDF khi không có mô hình embedding, dừng khi thiếu dữ liệu |
| `test_industry_filter.py` | 17 | Không có mô hình thì không lọc; độ tin cậy thấp và tổng xác suất chưa đạt ngưỡng thì không lọc; CV độ tin cậy thấp lọc theo xác suất cộng dồn, CV rõ ngành vẫn chỉ lấy top ngành; phân loại tin dùng chung vector đã lưu, mỗi tin chỉ sinh vector một lần; lọc xong còn quá ít tin thì bỏ lọc; chỉ tin cùng ngành được chấm và đề xuất; tin quá ít chữ vẫn được giữ; làm mới gợi ý vẫn lọc; tin khác ngành đã mở xem riêng không lọt vào đề xuất; CV ngành khác đổi danh sách; nhóm ngành của tin được dùng lại; sửa tin thì phân loại lại; mô hình mới thì phân loại lại; mô hình không dùng được thì không lọc; quy tắc so top-2 |
| `test_cumulative_filter_eval.py` | 16 | Quy tắc chọn ngành: CV rõ ngành lấy top ngành, CV chưa rõ ngành lấy tới khi đủ xác suất cộng dồn, đúng mức thì đủ, quá số ngành tối đa hoặc bản ghi lưu thiếu ngành thì không lọc; mô phỏng từng CV (giữ đúng, loại nhầm, không lọc); chỉ đo CV chưa rõ ngành; chỉ số của một cặp tham số; đề xuất cặp lọc mạnh nhất đạt mức giữ đúng, hòa thì chọn nhỏ hơn, không cặp nào đạt thì lấy cặp giữ đúng cao nhất; báo cáo không có nội dung CV |
| `test_job_classifier.py` | 18 | Mô hình nhóm nghề tắt mặc định trong kiểm thử; nạp và đặt tên có tiền tố `job-`; thiếu file, file hỏng, khác phiên bản, khác mô hình embedding hoặc cách chia đoạn thì không dùng; đoán nhóm nghề và bỏ qua tin quá ngắn; mô hình embedding lỗi; đổi nhóm nghề sang ngành CV; nhóm không có ngành tương ứng thì luôn giữ; nhãn của mô hình CV dùng nguyên; bộ lọc qua API giữ tin cùng lĩnh vực, loại tin khác lĩnh vực, giữ tin logistics; thiếu mô hình nhóm nghề thì dùng mô hình CV; thêm mô hình thì tin được phân loại lại; lời giải thích hiện đúng tên nhóm nghề hoặc tên ngành |
| `test_seed_jobs.py` | 8 | Đổi địa điểm, loại hình sang danh sách cố định; email tài khoản mẫu; chỉ lấy tin từ phần kiểm thử của mô hình nhóm nghề, lặp lại được; nạp tin, không tạo trùng khi chạy lại; tài khoản mẫu đăng nhập được; `--remove` xóa tài khoản, tin và dữ liệu gắn với tin (kể cả vector) nhưng giữ tài khoản thật; dừng khi thiếu dữ liệu |
| `test_llm_client.py` | 13 | Mặc định chưa cấu hình; thiếu key; chưa cấu hình thì không gọi mạng; gửi đúng địa chỉ, key, mô hình; chỉ gửi mức suy luận khi được cấu hình; câu trả lời sai dạng hoặc rỗng; hết giờ, mất kết nối, lỗi HTTP 429 và 401 đều thành `LLMError` |
| `test_match_explanation.py` | 16 | Mức phù hợp cùng ngưỡng với giao diện; xóa họ tên có dấu và không dấu; bỏ qua giá trị quá ngắn; bỏ email, số điện thoại, link và cắt độ dài; chỉ lấy vị trí và bằng cấp; bỏ mục trùng; câu lệnh chứa điểm, kỹ năng, ngành; dòng cách tính ghi đúng tỉ lệ đang áp dụng, tỉ lệ 60/40 khi điểm lưu tính theo mặc định, hoặc chỉ theo ngữ nghĩa khi tin không nêu kỹ năng; ghi rõ khi thiếu dữ liệu; bỏ markdown và gạch đầu dòng; câu trả lời quá ngắn hoặc quá dài; lọc thông tin cá nhân lọt vào câu trả lời |
| `test_match_explanation_api.py` | 13 | Chưa cấu hình LLM vẫn trả `200`; sinh và lưu vào `job_matches`; lần sau không gọi LLM nữa; tạo lại ghi đè; không gửi họ tên, email, số điện thoại, tên công ty; LLM lỗi hoặc lỗi bất ngờ vẫn xem được điểm; tạo lại lỗi vẫn giữ bản cũ; chưa chấm thì chấm trước; điểm đổi thì xóa, điểm giữ nguyên thì giữ lời giải thích; sai vai trò; tin không tồn tại |
| `test_explanation_eval.py` | 21 | Đếm câu; nhận tiếng Việt; phát hiện kỹ năng ngoài dữ liệu, số điểm sai, thông tin cá nhân; nhận tên tiếng Việt của kỹ năng; bộ 20 ca hợp lệ và câu lệnh đã ẩn thông tin cá nhân; chạy đánh giá bằng LLM giả; thử lại khi lỗi; ghi và đọc bảng chấm tay kể cả file Excel lưu bằng dấu chấm phẩy và bảng mã Windows; báo cáo đủ các phần; không ghi đè bảng đã chấm tay |
| `test_validation.py` | 9 | Mật khẩu ngắn; trường bắt buộc chỉ có khoảng trắng; cắt khoảng trắng thừa; định dạng số điện thoại đúng và sai; website thiếu giao thức; ba trường của tin tuyển dụng |

## Nguyên tắc khi thêm kiểm thử

- Dùng fixture `client` trong `conftest.py`, không tự tạo database trong từng file.
- Dùng các hàm trong `helpers.py` thay vì lặp lại đoạn tạo tài khoản.
- Mỗi lỗi được sửa nên kèm một kiểm thử tái hiện lỗi đó.
- Không dùng dữ liệu cá nhân thật trong kiểm thử.
- Không dùng CV thật. File PDF trong kiểm thử được tạo ngay lúc chạy bằng các
  hàm `build_pdf_bytes`, `build_pdf_without_text_bytes`,
  `build_encrypted_pdf_bytes` và `build_broken_pdf_bytes` trong `helpers.py`.
- Kiểm thử phần phân loại ngành không đọc thư mục `backend/data/`: dữ liệu giả
  được ghi vào thư mục tạm `tmp_path` của pytest.
- Kiểm thử phần huấn luyện không tải Sentence Transformers: fixture
  `fake_encoder` thay `embedding.encode_texts` bằng hàm băm từ thành vector.
- Kiểm thử không nạp `backend/models/industry_classifier.joblib` và
  `backend/models/job_classifier.joblib`: `conftest.py` đặt
  `INDUSTRY_CLASSIFIER_ENABLED=0` và `JOB_CLASSIFIER_ENABLED=0`. Test cần mô hình dùng
  `tests/industry_fakes.py` để huấn luyện một mô hình nhỏ trong thư mục tạm.
- Kiểm thử không phụ thuộc Tesseract: `conftest.py` đặt `OCR_ENABLED=0`. Test cần
  OCR tự bật lại; phần lớn dùng hàm giả, ba test dùng Tesseract thật sẽ tự bỏ
  qua (skip) nếu máy chưa cài.
- Kiểm thử không gọi LLM thật và không cần API key: dùng `install_fake_llm` trong
  `tests/llm_fakes.py`.
