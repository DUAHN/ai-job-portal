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

Toàn bộ 60 kiểm thử backend phải pass, lint không báo lỗi và build thành công
trước khi commit.

## Cách tổ chức

Mỗi kiểm thử chạy trên một database SQLite riêng nằm trong bộ nhớ, được tạo mới
và xóa đi sau mỗi lần chạy. Database thật `backend/job_portal.db` không bị đụng
tới.

| File | Nội dung |
|---|---|
| `tests/conftest.py` | Fixture `client` và `session_factory` dùng chung, pytest tự nạp |
| `tests/helpers.py` | Các hàm dựng dữ liệu: tạo tài khoản, hồ sơ, tin tuyển dụng, đơn ứng tuyển |

## Phạm vi

| File | Số lượng | Nội dung |
|---|---:|---|
| `test_auth.py` | 1 | Luồng tích hợp xuyên suốt: đăng ký, đăng nhập, hồ sơ hai vai trò, đăng tin, ứng tuyển, hủy ứng tuyển |
| `test_dependencies.py` | 2 | Dependency kiểm tra vai trò cho phép và từ chối đúng |
| `test_security.py` | 8 | API cần đăng nhập trả `401`; token dị dạng, hết hạn, ký bằng khóa khác, trỏ tới tài khoản không tồn tại đều bị từ chối; mật khẩu không lọt ra response; email không phân biệt hoa thường |
| `test_permissions.py` | 9 | Hai vai trò không dùng được API của nhau; nhà tuyển dụng không đọc, sửa được tin và ứng viên của doanh nghiệp khác; ứng viên chỉ thấy và hủy được đơn của mình; chưa có hồ sơ thì không ứng tuyển, không đăng tin; không ứng tuyển trùng hoặc vào tin đã tạm dừng |
| `test_public_jobs.py` | 12 | Tìm kiếm theo tiêu đề, mô tả, yêu cầu, tên doanh nghiệp; lọc đơn và lọc kết hợp; phân trang không trùng dữ liệu; tin tạm dừng bị loại khỏi kết quả và dropdown; tham số phân trang sai; danh sách giá trị cố định và việc từ chối giá trị lạ |
| `test_application_status.py` | 7 | Trạng thái mặc định; chuyển qua đủ bốn trạng thái và cả hai bên đều thấy đúng; doanh nghiệp khác bị chặn; ứng viên bị chặn; giá trị lạ bị từ chối; đơn không tồn tại; trạng thái reset khi ứng tuyển lại |
| `test_admin.py` | 12 | Đăng ký công khai không tạo được admin; hai vai trò kia bị chặn khỏi mọi API quản trị; số liệu tổng quan; khóa tài khoản khiến đăng nhập bị từ chối; admin không tự khóa mình; ẩn và hiện lại tin; dữ liệu của tài khoản bị khóa bị ẩn rồi hiện lại đúng |
| `test_validation.py` | 9 | Mật khẩu ngắn; trường bắt buộc chỉ có khoảng trắng; cắt khoảng trắng thừa; định dạng số điện thoại đúng và sai; website thiếu giao thức; ba trường của tin tuyển dụng |

## Nguyên tắc khi thêm kiểm thử

- Dùng fixture `client` trong `conftest.py`, không tự tạo database trong từng file.
- Dùng các hàm trong `helpers.py` thay vì lặp lại đoạn tạo tài khoản.
- Mỗi lỗi được sửa nên kèm một kiểm thử tái hiện lỗi đó.
- Không dùng dữ liệu cá nhân thật trong kiểm thử.
