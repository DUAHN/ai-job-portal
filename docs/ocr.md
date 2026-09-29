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
| `backend/app/cv_ocr.py` | Tìm dữ liệu ngôn ngữ của Tesseract, đọc chữ từng trang |
| `backend/app/cv_text.py` | Gọi OCR khi PDF không có lớp văn bản, gán trạng thái |
| `backend/app/config.py` | Các biến `OCR_*` |
| `frontend/src/lib/cvFile.ts` | Nhãn "Đã đọc bằng OCR" và lời nhắc kiểm tra lại |
| `backend/tests/test_cv_ocr.py` | Kiểm thử phần OCR |

## 3. Cách làm

1. PyMuPDF chuyển từng trang thành ảnh ở `OCR_DPI` (mặc định 300 dpi) và gọi
   Tesseract qua hàm `page.get_textpage_ocr`, ngôn ngữ `vie+eng`.
2. Chỉ đọc tối đa `OCR_MAX_PAGES` trang đầu (mặc định 5) để việc tải CV không
   phải chờ lâu. Trang nào lỗi thì bỏ qua trang đó.
3. Kết quả dưới 20 ký tự (không tính khoảng trắng) bị coi là không đọc được, để
   không lưu vài ký tự rác nhận nhầm từ ảnh chân dung hay logo.
4. Văn bản được chuẩn hóa giống văn bản đọc trực tiếp rồi lưu với trạng thái
   `completed_ocr`.

Mọi lỗi của OCR đều được bắt lại. OCR hỏng thì CV vẫn được lưu với trạng thái
`no_text` như khi chưa có OCR.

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

Danh sách phải có `eng` và `vie`. Nếu thiếu `vie`, tải file `vie.traineddata` từ
kho `tesseract-ocr/tessdata` trên GitHub và chép vào thư mục `tessdata`.

## 6. Cấu hình

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `OCR_ENABLED` | `1` | Đặt `0` để tắt OCR |
| `OCR_LANGUAGE` | `vie+eng` | Ngôn ngữ nhận dạng, nối bằng dấu cộng |
| `OCR_DPI` | `300` | Độ phân giải khi chuyển trang thành ảnh |
| `OCR_MAX_PAGES` | `5` | Số trang đầu tối đa được đọc |
| `OCR_TESSDATA_DIR` | tự tìm | Thư mục `tessdata`, chỉ cần khi cài ở nơi khác |

## 7. Giới hạn

- OCR có thể sai dấu tiếng Việt hoặc sai chữ khi ảnh mờ, nghiêng, chữ nhỏ. Phần
  trích xuất so khớp tiêu đề mục ở dạng bỏ dấu nên chịu được một phần lỗi dấu.
- CV trình bày nhiều cột có thể bị đọc lẫn dòng giữa các cột.
- Mỗi trang mất khoảng 0,5 đến vài giây tùy máy; CV 5 trang có thể làm việc tải
  lên chậm hơn rõ rệt.
- Ảnh chụp trong PDF chỉ được đọc khi cả trang không có lớp văn bản. PDF vừa có
  chữ vừa có ảnh chụp đoạn văn thì phần ảnh không được đọc.
- CV đã lưu với trạng thái `no_text` trước khi cài Tesseract cần tải lên lại.
- Chất lượng OCR chưa được đo bằng số liệu; phần đánh giá (CER, WER, tỉ lệ kỹ
  năng còn trích xuất đúng) làm ở bước sau.
