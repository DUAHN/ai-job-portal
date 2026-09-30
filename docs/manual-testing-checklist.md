# Danh sách kiểm tra thủ công

Chạy trước mỗi lần nộp hoặc merge về nhánh chính. Bắt đầu từ database sạch: dừng
backend, xóa `backend/job_portal.db`, khởi động lại backend.

## 0. Chuẩn bị

- [ ] Backend chạy, mở được http://127.0.0.1:8000/docs
- [ ] Frontend chạy, mở được http://localhost:5173
- [ ] Trang chủ hiện "Đã kết nối backend"
- [ ] Tạo tài khoản quản trị viên bằng `create_admin.py`

## 1. Đăng ký và đăng nhập

- [ ] Bấm Đăng ký khi form trống: cả ba ô hiện lỗi tiếng Việt ngay dưới ô
- [ ] Mật khẩu dưới 8 ký tự: báo lỗi ở ô mật khẩu
- [ ] Hai ô mật khẩu khác nhau: báo "Hai mật khẩu không khớp"
- [ ] Đăng ký lại bằng email đã tồn tại: báo email đã được sử dụng
- [ ] Đăng nhập sai mật khẩu: báo sai email hoặc mật khẩu
- [ ] Đăng nhập đúng: chuyển sang trang Việc làm, thanh trên hiện email và vai trò
- [ ] Nhấn F5: vẫn đăng nhập, không bị đá về trang đăng nhập
- [ ] Đăng xuất: quay về trang chủ, thanh trên hiện nút Đăng nhập

## 2. Điều hướng và phân quyền

- [ ] Mở thẳng `/candidate/applications` khi chưa đăng nhập: chuyển về `/login`
- [ ] Đăng nhập bằng ứng viên rồi mở `/employer/jobs`: hiện trang 403
- [ ] Đăng nhập bằng ứng viên rồi mở `/admin`: hiện trang 403
- [ ] Mở `/duong-dan-khong-ton-tai`: hiện trang 404
- [ ] Thanh điều hướng đổi theo vai trò; chỉ admin thấy mục Quản trị
- [ ] Nút Back của trình duyệt hoạt động đúng trên mọi trang

## 3. Hồ sơ

- [ ] Ứng viên mới: form hồ sơ trống, không báo lỗi
- [ ] Để tên toàn khoảng trắng rồi Lưu: báo lỗi ở ô tên
- [ ] Nhập số điện thoại `abc`: báo lỗi định dạng
- [ ] Nhập `0901234567`: lưu thành công
- [ ] Nhập tên có khoảng trắng thừa hai đầu, lưu rồi F5: khoảng trắng đã bị cắt
- [ ] Nhà tuyển dụng nhập website `example.com`: báo phải có http:// hoặc https://
- [ ] Nhập `https://example.com`: lưu thành công

## 4. Tin tuyển dụng

- [ ] Nhà tuyển dụng chưa có hồ sơ vào Quản lý tin: hiện nhắc tạo hồ sơ kèm liên kết
- [ ] Bấm Đăng tin khi form trống: ba ô bắt buộc hiện lỗi
- [ ] Địa điểm và loại hình là dropdown, không gõ tay được
- [ ] Đăng tin thành công: tin xuất hiện trong danh sách với nhãn "Đang tuyển"
- [ ] Bấm Sửa: form nạp đúng dữ liệu cũ, kể cả hai dropdown
- [ ] Bấm Tạm dừng: nhãn đổi thành "Đã tạm dừng"
- [ ] Bấm Mở lại: nhãn trở lại "Đang tuyển"

## 5. Tìm kiếm và lọc việc làm

- [ ] Danh sách hiện đúng các tin đang tuyển, không hiện tin đã tạm dừng
- [ ] Gõ từ khóa rồi bấm Tìm kiếm: kết quả thu hẹp, địa chỉ trên trình duyệt đổi
- [ ] Chọn địa điểm: kết quả thu hẹp tiếp, giữ nguyên từ khóa
- [ ] Bấm Back: quay lại kết quả trước đó, ô tìm kiếm khớp lại
- [ ] Bấm Xóa bộ lọc: về danh sách đầy đủ, ô tìm kiếm trống
- [ ] Từ khóa không khớp gì: hiện thông báo không tìm thấy kèm nút xóa bộ lọc
- [ ] Với hơn 5 tin: hiện phân trang, Trang sau hoạt động, nút bị khóa ở trang cuối
- [ ] Sao chép địa chỉ có bộ lọc, mở ở tab mới: ra đúng kết quả đó

## 6. Ứng tuyển

- [ ] Khách chưa đăng nhập mở chi tiết tin: hiện lời nhắc đăng nhập kèm liên kết
- [ ] Ứng viên chưa có hồ sơ bấm Ứng tuyển: báo lỗi kèm nút tạo hồ sơ
- [ ] Ứng viên có hồ sơ bấm Ứng tuyển: nút đổi thành "Đã ứng tuyển"
- [ ] Quay lại danh sách việc làm: tin đó có nhãn "Đã ứng tuyển"
- [ ] Trang Đã ứng tuyển: tin xuất hiện với trạng thái "Chờ xem xét"
- [ ] Bấm Hủy ứng tuyển, xác nhận: tin biến mất khỏi danh sách
- [ ] Ứng tuyển lại tin vừa hủy: thành công, trạng thái về "Chờ xem xét"

## 7. Duyệt ứng viên

- [ ] Nhà tuyển dụng bấm Xem ứng viên: thấy tên, email, địa điểm của ứng viên
- [ ] Bấm "Đã chấp nhận": nhãn trạng thái đổi ngay
- [ ] Ứng viên đăng nhập lại: trang Đã ứng tuyển hiện "Đã được chấp nhận"
- [ ] Thử "Đã từ chối" và "Đang xem xét": cả hai bên đều đổi đúng

## 8. Tin bị tạm dừng

- [ ] Ứng viên ứng tuyển một tin, sau đó nhà tuyển dụng tạm dừng tin đó
- [ ] Trang Đã ứng tuyển của ứng viên: hiện nhãn xám "Tin đã tạm dừng" kèm ghi chú
- [ ] Tiêu đề tin không còn là liên kết
- [ ] Vẫn bấm được Hủy ứng tuyển
- [ ] Tin không còn trong danh sách việc làm công khai

## 9. Quản trị

- [ ] Đăng nhập admin: thấy 7 ô số liệu, con số khớp với dữ liệu đang có
- [ ] Tab Tài khoản: dòng của chính admin hiện "Không thể tự khóa"
- [ ] Khóa một ứng viên: nhãn đổi thành "Đã khóa"
- [ ] Đăng nhập bằng tài khoản vừa khóa: báo "Tài khoản đã bị khóa"
- [ ] Nhà tuyển dụng xem ứng viên của tin: ứng viên bị khóa đã biến mất
- [ ] Mở khóa lại: ứng viên đó xuất hiện trở lại
- [ ] Khóa một nhà tuyển dụng: tin của họ biến mất khỏi danh sách việc làm
- [ ] Ứng viên đã ứng tuyển tin đó: thấy nhãn "Không khả dụng"
- [ ] Mở khóa nhà tuyển dụng: tin và nhãn trở lại bình thường
- [ ] Tab Tin tuyển dụng: admin thấy cả tin đã tạm dừng, ẩn và hiện lại được

## 10. CV của ứng viên

- [ ] Ứng viên chưa có hồ sơ mở trang CV của tôi: hiện nhắc tạo hồ sơ kèm liên kết
- [ ] Chọn một file `.docx` rồi Tải lên: báo lỗi ngay dưới ô chọn file, không gửi lên server
- [ ] Chọn file PDF lớn hơn 5 MB: báo vượt quá dung lượng cho phép
- [ ] Tải lên PDF xuất từ Word: badge xanh "Đã đọc được nội dung", nội dung text hiện bên dưới
- [ ] Máy đã cài Tesseract kèm tiếng Việt, tải lên PDF dạng ảnh hoặc bản scan: badge vàng "Đã đọc bằng OCR" kèm lời nhắc kiểm tra lại, nội dung text hiện bên dưới
- [ ] Máy chưa cài Tesseract (hoặc đặt `OCR_ENABLED=0` trong `backend\.env` rồi khởi động lại backend), tải lên PDF dạng ảnh: badge vàng "Chưa đọc được chữ" kèm lời giải thích
- [ ] Tải lên file thứ hai: thông tin đổi sang file mới, chỉ còn một CV
- [ ] Kiểm tra `backend\uploads\cvs`: chỉ còn đúng một file, tên là chuỗi ngẫu nhiên
- [ ] Bấm Tải file PDF về: file tải xuống mở được và đúng tên gốc
- [ ] Bấm Xóa CV rồi xác nhận: trang báo chưa có CV, file trong thư mục uploads cũng biến mất
- [ ] Đăng nhập bằng nhà tuyển dụng: thanh điều hướng không có mục CV của tôi
- [ ] Nhà tuyển dụng mở thẳng `/candidate/cv`: hiện trang 403
- [ ] Source Control của VS Code không hiện thư mục `uploads`

## 11. Trích xuất thông tin từ CV

- [ ] Tải lên PDF có chữ: khung "Thông tin trích xuất từ CV" hiện ngay bên dưới
- [ ] Kỹ năng hiện dạng chip, học vấn và kinh nghiệm hiện đúng tên trường, tên công ty và thời gian
- [ ] Dòng cuối khung ghi phương pháp `rule-based-v1` và thời điểm trích xuất
- [ ] Bấm Trích xuất lại: nội dung tải lại, thời điểm trích xuất đổi
- [ ] Tải lên PDF dạng ảnh khi chưa có OCR: khung vàng báo chưa đọc được chữ nên chưa trích xuất được
- [ ] Tải lên PDF dạng ảnh khi đã có OCR: khung trích xuất có kỹ năng, học vấn, kinh nghiệm; chữ tiếng Việt giữ được dấu
- [ ] Tải lên CV khác: kết quả trích xuất đổi theo CV mới
- [ ] Xóa CV: khung trích xuất biến mất
- [ ] Nhà tuyển dụng gọi thẳng `/candidate/cv/extraction` trên Swagger: nhận `403`

## 11b. Nhóm ngành của CV

- [ ] Tải lên PDF có chữ: khung "Nhóm ngành của CV" hiện tên ngành tiếng Việt, độ tin cậy và ba thanh xác suất
- [ ] Tải lên CV ngành khác (ví dụ CV kế toán sau CV lập trình): nhóm ngành đổi theo
- [ ] Tải CV mà độ tin cậy dưới 50%: khung hiện nhãn vàng "Chưa xác định rõ ngành", lời nhắc không lọc theo ngành, các ngành gần nhất hiện màu xám kèm chữ "chỉ để tham khảo"; khung gợi ý việc làm báo đang hiện tin của mọi ngành
- [ ] Bấm Phân loại lại: thời điểm phân loại đổi, kết quả giữ nguyên
- [ ] Tải lên PDF dạng ảnh: khung báo chưa đọc được chữ, nút Phân loại lại bị mờ
- [ ] Xóa CV: khung nhóm ngành biến mất
- [ ] Đổi tên tạm file `backend/models/industry_classifier.joblib` rồi khởi động lại backend: tải CV vẫn thành công, khung báo chưa được phân loại, bấm Phân loại lại hiện lỗi mô hình chưa sẵn sàng. Đổi tên lại như cũ sau khi thử
- [ ] Nhà tuyển dụng gọi thẳng `/candidate/cv/classification` trên Swagger: nhận `403`

## 12. Điểm phù hợp và việc làm được đề xuất

- [ ] Đăng một tin đúng ngành với CV và một tin trái ngành hẳn
- [ ] Ứng viên tải CV lên: khối "Việc làm phù hợp với CV của bạn" hiện ở cuối trang CV của tôi
- [ ] Tin đúng ngành đứng trên, điểm cao hơn hẳn tin trái ngành
- [ ] Mỗi dòng gợi ý có tên tin, doanh nghiệp, địa điểm, điểm, thanh màu và kỹ năng
- [ ] Bấm tên tin trong danh sách gợi ý: chuyển sang trang chi tiết đúng tin đó
- [ ] Trang chi tiết việc làm hiện khối "Mức độ phù hợp với CV của bạn" phía trên nút Ứng tuyển
- [ ] Khối này có điểm tổng, hai điểm thành phần, kỹ năng đã có và kỹ năng còn thiếu
- [ ] Dòng cuối khối ghi tên mô hình và thời điểm chấm
- [ ] Bấm Chấm lại: thời điểm chấm đổi, điểm giữ nguyên nếu tin không đổi
- [ ] Bấm Làm mới gợi ý: danh sách tải lại, không sinh thêm dòng trùng
- [ ] Tải lên một CV khác hẳn ngành: cả khối trích xuất và khối gợi ý tự đổi, không cần F5
- [ ] Nhà tuyển dụng tạm dừng tin: tin đó biến mất khỏi danh sách gợi ý của ứng viên
- [ ] Ứng viên chưa tải CV mở trang chi tiết việc làm: hiện nhắc tải CV kèm liên kết
- [ ] Ứng viên chưa có hồ sơ: hiện nhắc tạo hồ sơ kèm liên kết
- [ ] Đăng xuất rồi mở lại trang chi tiết việc làm: khối điểm phù hợp không hiện
- [ ] Đăng nhập bằng nhà tuyển dụng mở trang chi tiết việc làm: khối điểm phù hợp không hiện
- [ ] Nhà tuyển dụng gọi thẳng `/candidate/job-recommendations` trên Swagger: nhận `403`

## 12b. Lọc việc làm theo nhóm ngành

Chuẩn bị: một nhà tuyển dụng đăng ít nhất 3 tin công nghệ thông tin và 2 tin
ngành khác (ví dụ đầu bếp, kế toán), mỗi tin có mô tả vài câu.

- [ ] Tải CV lập trình viên: khối gợi ý hiện dòng "Đang ưu tiên tin thuộc nhóm ngành ..." kèm số tin còn lại trên tổng số tin
- [ ] Danh sách gợi ý chỉ gồm tin thuộc ngành trong dòng giải thích
- [ ] Mở trực tiếp một tin đầu bếp: vẫn xem được điểm phù hợp; quay lại trang CV, tin đó không lọt vào danh sách gợi ý
- [ ] Sửa một tin đầu bếp thành nội dung lập trình, bấm Làm mới gợi ý: tin đó xuất hiện trong danh sách
- [ ] Tạm dừng bớt tin công nghệ thông tin cho tới khi còn dưới 3 tin, bấm Làm mới gợi ý: dòng giải thích báo đang hiện tin của mọi ngành
- [ ] Tải CV ngành khác: dòng giải thích và danh sách gợi ý đổi theo

## 12c. Lời giải thích bằng AI

Chuẩn bị: điền `LLM_API_KEY` trong `backend/.env` rồi khởi động lại backend.

- [ ] Mở trang chi tiết một tin: điểm hiện trước, sau vài giây khối "Vì sao có mức phù hợp này" hiện 3 đến 5 câu tiếng Việt
- [ ] Lời giải thích chỉ nhắc kỹ năng có trong hai danh sách đã có và còn thiếu, không nêu số điểm khác
- [ ] Lời giải thích không chứa họ tên, email, số điện thoại của ứng viên
- [ ] Tải lại trang (F5): lời giải thích hiện ngay, không phải chờ
- [ ] Bấm Tạo lại: hiện "Đang viết lại...", sau đó nội dung được viết mới
- [ ] Bấm Chấm lại khi tin không đổi: lời giải thích giữ nguyên
- [ ] Nhà tuyển dụng sửa yêu cầu của tin, ứng viên bấm Chấm lại: điểm đổi và lời giải thích được viết lại
- [ ] Xóa `LLM_API_KEY`, khởi động lại backend, mở một tin chưa từng xem: khối báo chức năng chưa được bật, không có nút Tạo lại, điểm vẫn hiện bình thường
- [ ] Điền key sai, mở một tin chưa từng xem: khối báo chưa tạo được lời giải thích, điểm vẫn hiện bình thường. Điền lại key đúng sau khi thử
- [ ] Nhà tuyển dụng gọi thẳng `/candidate/jobs/{job_id}/match/explanation` trên Swagger: nhận `403`

## 13. Giao diện

- [ ] Thu cửa sổ xuống chiều rộng điện thoại: không có thanh cuộn ngang
- [ ] Danh sách việc làm chuyển về một cột
- [ ] Bảng trong trang quản trị cuộn ngang được trong khung riêng
- [ ] Mọi thông báo lỗi hiển thị nền đỏ, thông báo thành công nền xanh
