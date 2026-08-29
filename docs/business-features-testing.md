# Kiểm thử chức năng nghiệp vụ

## Phạm vi

Hệ thống hiện hỗ trợ:

- Xác thực bằng JWT.
- Phân quyền ứng viên, nhà tuyển dụng và quản trị viên.
- Ứng viên tạo và cập nhật hồ sơ cá nhân.
- Nhà tuyển dụng tạo và cập nhật hồ sơ doanh nghiệp.
- Nhà tuyển dụng tạo, xem, sửa, tạm dừng và mở lại việc làm.
- Ứng viên và khách xem danh sách, chi tiết việc làm đang hoạt động.
- Giao diện đăng ký, đăng nhập, đăng xuất và khôi phục phiên.

## Ma trận phân quyền

| Chức năng | Khách | Ứng viên | Nhà tuyển dụng | Quản trị viên |
|---|---:|---:|---:|---:|
| Xem việc làm đang hoạt động | Có | Có | Có | Có |
| Quản lý hồ sơ ứng viên | Không | Có | Không | Không |
| Quản lý hồ sơ doanh nghiệp | Không | Không | Có | Không |
| Tạo và quản lý việc làm | Không | Không | Có | Không |

Người chưa đăng nhập nhận mã `401` khi gọi API được bảo vệ.

Người đã đăng nhập nhưng sai vai trò nhận mã `403`.

## API chính

### Authentication

- `POST /auth/register`
- `POST /auth/login`
- `GET /auth/me`

### Hồ sơ ứng viên

- `GET /candidate/profile`
- `PUT /candidate/profile`

### Hồ sơ nhà tuyển dụng

- `GET /employer/profile`
- `PUT /employer/profile`

### Quản lý việc làm

- `POST /employer/jobs`
- `GET /employer/jobs`
- `GET /employer/jobs/{job_id}`
- `PUT /employer/jobs/{job_id}`

### Việc làm công khai

- `GET /jobs`
- `GET /jobs/{job_id}`
