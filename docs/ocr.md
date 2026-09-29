# Đọc CV dạng ảnh bằng OCR

Tài liệu mô tả cách hệ thống đọc chữ từ CV không có lớp văn bản (PDF scan, PDF
ghép từ ảnh chụp), cách cài đặt, cấu hình và giới hạn.

## 1. Vị trí trong quy trình

```
File PDF → cv_text.py: đọc lớp văn bản bằng PyMuPDF
             ├─ có chữ     → completed
             └─ không có chữ → cv_ocr.py: OCR bằng Tesseract
                               ├─ đọc được  → completed_ocr
                               └─ không được → no_text
```

OCR chỉ chạy khi PDF không có lớp văn bản, và chạy ngay trong request tải CV lên.
Văn bản OCR được lưu vào `cvs.extracted_text` giống văn bản đọc trực tiếp, nên
các bước sau (trích xuất, phân loại ngành, so khớp, lời giải thích) không phải
sửa gì.

## 2. Các file liên quan

| File | Vai trò |
|---|---|
| `backend/app/cv_ocr.py` | Tìm chương trình và dữ liệu ngôn ngữ của Tesseract, đọc chữ từng trang |
| `backend/app/cv_text.py` | Gọi OCR khi PDF không có lớp văn bản, gán trạng thái |
| `backend/app/config.py` | Các biến `OCR_*` |
| `frontend/src/lib/cvFile.ts` | Nhãn "Đã đọc bằng OCR" và lời nhắc kiểm tra lại |
| `backend/tests/test_cv_ocr.py` | Kiểm thử phần OCR |
| `backend/ml/evaluate_ocr.py` | Script đánh giá chất lượng OCR trên tập CV tiếng Việt |
| `backend/tests/test_ocr_eval.py` | Kiểm thử script đánh giá |

## 3. Cách làm

1. PyMuPDF chuyển từng trang thành ảnh PNG đen trắng ở `OCR_DPI` (mặc định
   300 dpi).
2. Ảnh được gửi thẳng cho chương trình `tesseract` qua stdin, ngôn ngữ `vie`,
   chế độ bố cục tự động (`--psm 3`). Chữ đọc được lấy từ stdout.
3. Chỉ đọc tối đa `OCR_MAX_PAGES` trang đầu (mặc định 5) để việc tải CV không
   phải chờ lâu. Trang nào lỗi thì bỏ qua trang đó.
4. Kết quả dưới 20 ký tự (không tính khoảng trắng) bị coi là không đọc được, để
   không lưu vài ký tự rác nhận nhầm từ ảnh chân dung hay logo.
5. Văn bản được chuẩn hóa giống văn bản đọc trực tiếp rồi lưu với trạng thái
   `completed_ocr`.

Mọi lỗi của OCR đều được bắt lại. OCR hỏng thì CV vẫn được lưu với trạng thái
`no_text` như khi chưa có OCR.

### Vì sao không dùng hàm OCR có sẵn của PyMuPDF

Bản đầu dùng `page.get_textpage_ocr` của PyMuPDF. Khi chạy đánh giá trên 48 CV
tiếng Việt, CER chỉ khoảng 2% nhưng tỉ lệ kỹ năng còn trích xuất được chỉ 16%.
Nguyên nhân: PyMuPDF không lấy dấu cách từ Tesseract mà tự đoán dấu cách từ khoảng
hở giữa các ký tự. Chữ tiếng Việt có dấu chồng (ế, ề, ộ, ị…) làm khoảng hở hẹp
lại, nên nhiều từ bị dính nhau: "KẾTOÁN", "NGHỀNGHIỆP", "vịtrí". Tiêu đề
"KỸ NĂNG" không còn khớp danh sách tiêu đề, cả mục kỹ năng bị bỏ qua. CER không
thấy lỗi này vì chỉ thiếu dấu cách, còn tỉ lệ kỹ năng thì có.

Kết quả của chính chương trình Tesseract giữ đúng dấu cách, nên hệ thống gọi thẳng
chương trình này. Cách gọi cũng giữ nguyên các dòng có dấu `|` thay vì tách thành
nhiều dòng, giúp đọc đúng tên trường, bằng cấp, vị trí công việc.

Ngôn ngữ mặc định là `vie` thay vì `vie+eng`: gói tiếng Việt đọc được cả chữ tiếng
Anh, còn khi ghép thêm `eng`, Tesseract hay chọn nhầm mô hình tiếng Anh cho các
dòng viết hoa và làm mất dấu tiêu đề.

## 4. Kiểm tra gói ngôn ngữ

Tesseract cần một file dữ liệu cho mỗi ngôn ngữ, ví dụ `vie.traineddata`. Nếu
thiếu file của một ngôn ngữ, Tesseract **không báo lỗi** mà chỉ in cảnh báo rồi
đọc bằng các ngôn ngữ còn lại. Khi đó chữ có dấu bị đọc sai mà không ai biết.

Vì vậy `cv_ocr.py` tự kiểm tra thư mục `tessdata` có đủ file của mọi ngôn ngữ
trong `OCR_LANGUAGE`. Thiếu thì coi như OCR không dùng được. Thư mục được tìm lần
lượt ở:

1. `OCR_TESSDATA_DIR` trong `backend\.env`.
2. Biến môi trường `TESSDATA_PREFIX`.
3. Nơi PyMuPDF tự tìm thấy Tesseract.
4. Nơi cài mặc định trên Windows: `C:\Program Files\Tesseract-OCR\tessdata`.

Chương trình `tesseract` được tìm ở `OCR_TESSERACT_CMD`, trong PATH của hệ
thống, cạnh thư mục `tessdata` vừa tìm được, rồi nơi cài mặc định trên Windows.
Thiếu một trong hai thứ thì OCR không dùng được.

Kết quả tìm được lưu lại cho cả vòng đời backend. Cài hoặc đổi Tesseract xong
phải khởi động lại backend.

## 5. Cài đặt trên Windows

1. Tải bộ cài của UB Mannheim tại https://github.com/UB-Mannheim/tesseract/wiki.
2. Ở bước chọn thành phần, mở **Additional language data** và tích
   **Vietnamese**.
3. Kiểm tra:

```powershell
& "C:\Program Files\Tesseract-OCR\tesseract.exe" --list-langs
```

Danh sách phải có `vie`. Nếu thiếu `vie`, tải file `vie.traineddata` từ
kho `tesseract-ocr/tessdata` trên GitHub và chép vào thư mục `tessdata`.

## 6. Cấu hình

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `OCR_ENABLED` | `1` | Đặt `0` để tắt OCR |
| `OCR_LANGUAGE` | `vie` | Ngôn ngữ nhận dạng, nối bằng dấu cộng nếu cần nhiều ngôn ngữ |
| `OCR_DPI` | `300` | Độ phân giải khi chuyển trang thành ảnh |
| `OCR_MAX_PAGES` | `5` | Số trang đầu tối đa được đọc |
| `OCR_TESSDATA_DIR` | tự tìm | Thư mục `tessdata`, chỉ cần khi cài ở nơi khác |
| `OCR_TESSERACT_CMD` | tự tìm | Đường dẫn `tesseract.exe`, chỉ cần khi cài ở nơi khác và không có trong PATH |

## 7. Giới hạn

- OCR có thể sai dấu tiếng Việt hoặc sai chữ khi ảnh mờ, nghiêng, chữ nhỏ. Phần
  trích xuất so khớp tiêu đề mục ở dạng bỏ dấu nên chịu được một phần lỗi dấu.
- CV trình bày nhiều cột có thể bị đọc lẫn dòng giữa các cột.
- Mỗi trang mất khoảng một đến vài giây tùy máy; CV 5 trang có thể làm việc tải
  lên chậm hơn rõ rệt.
- Ảnh chụp trong PDF chỉ được đọc khi cả trang không có lớp văn bản. PDF vừa có
  chữ vừa có ảnh chụp đoạn văn thì phần ảnh không được đọc.
- CV đã lưu với trạng thái `no_text` trước khi cài Tesseract cần tải lên lại.

## 8. Đánh giá chất lượng

Script `backend/ml/evaluate_ocr.py` đo chất lượng OCR trên tập CV tiếng Việt ở
`backend/data/private/` (cùng tập dùng để kiểm thử mô hình phân loại ngành).

Các CV này có lớp văn bản nên biết chính xác nội dung đúng. Script chụp từng CV
thành PDF chỉ có ảnh theo hai điều kiện, cho OCR của hệ thống đọc lại rồi so với
văn bản gốc:

| Điều kiện | Cách tạo ảnh |
|---|---|
| Ảnh rõ nét | 200 dpi, không nghiêng, không nhiễu, JPEG chất lượng 85 |
| Giả lập scan | 150 dpi, nghiêng 0,8 độ, nền xám, nhiễu hạt, JPEG chất lượng 60 |

CV dạng `.txt` được vẽ thành trang A4 bằng font có dấu tiếng Việt (Arial trên
Windows) trước khi chụp.

| Chỉ số | Cách tính |
|---|---|
| CER | Khoảng cách Levenshtein giữa hai chuỗi ký tự chia cho số ký tự gốc |
| CER khi bỏ dấu | Như CER nhưng bỏ dấu tiếng Việt và chữ hoa ở cả hai phía; phần chênh với CER là lỗi chỉ nằm ở dấu |
| WER | Như CER nhưng tính trên danh sách từ |
| Kỹ năng gốc còn trích xuất được | Trong các kỹ năng `cv_extract.py` lấy được từ văn bản gốc, bao nhiêu phần trăm vẫn lấy được từ văn bản OCR |
| Kỹ năng thừa | Số kỹ năng lấy được từ văn bản OCR mà văn bản gốc không có |
| Thời gian | Số giây OCR cho mỗi trang |

Hai văn bản được chuẩn hóa Unicode NFC và gộp khoảng trắng trước khi so, nên
khác biệt về xuống dòng không bị tính là lỗi.

Cách chạy, tại thư mục `backend` (cần Tesseract kèm tiếng Việt, xem mục 5):

```powershell
.venv\Scripts\python.exe -m ml.evaluate_ocr
```

Tùy chọn: `--limit N` chạy thử N CV đầu, `--save-images` lưu các PDF ảnh đã tạo
vào `backend/data/ocr_eval/images/` để mở ra xem.

Kết quả ghi vào `docs/ocr-results.md` (số liệu tổng hợp và theo mã `vi-001`...,
không chứa nội dung CV) và `backend/data/ocr_eval/results.json` (không commit).

Giới hạn của cách đánh giá:

- Ảnh tạo từ PDF có chữ sạch hơn ảnh chụp thật (không có bóng, nếp gấp, phối
  cảnh), nên kết quả thực tế có thể kém hơn.
- CER và WER tính trên toàn văn, nên thứ tự dòng bị đảo (CV hai cột) cũng bị
  tính là lỗi dù chữ đọc đúng.
