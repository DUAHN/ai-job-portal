"""Danh sách giá trị cố định mà nhà tuyển dụng được chọn khi đăng tin.

Đây là nguồn dữ liệu duy nhất cho cả backend và frontend: backend dùng để
kiểm tra dữ liệu gửi lên, frontend gọi API /job-options để đổ vào dropdown.
"""

# Một số tỉnh thành tiêu biểu, chưa phải danh sách đầy đủ 63 tỉnh thành.
JOB_LOCATIONS: tuple[str, ...] = (
    "Hà Nội",
    "TP. Hồ Chí Minh",
    "Đà Nẵng",
    "Hải Phòng",
    "Cần Thơ",
    "Bình Dương",
    "Đồng Nai",
    "Khánh Hòa",
    "Bắc Ninh",
    "Thừa Thiên Huế",
    "Làm việc từ xa",
)

EMPLOYMENT_TYPES: tuple[str, ...] = (
    "Toàn thời gian",
    "Bán thời gian",
)
