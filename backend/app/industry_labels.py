"""Danh sách nhóm ngành dùng cho mô hình phân loại CV.

Nhãn giữ nguyên 24 ngành của bộ Resume Dataset công khai trên Kaggle, để
kết quả so sánh được với các nghiên cứu khác dùng cùng bộ dữ liệu. Mỗi nhãn
có thêm tên tiếng Việt để hiển thị trên giao diện.

Đây là nguồn nhãn duy nhất cho cả script chuẩn bị dữ liệu, script huấn luyện
và module dự đoán.
"""

import re


# Mã nhãn (đúng như trong bộ dữ liệu) và tên tiếng Việt tương ứng.
INDUSTRY_LABELS: dict[str, str] = {
    "ACCOUNTANT": "Kế toán",
    "ADVOCATE": "Luật",
    "AGRICULTURE": "Nông nghiệp",
    "APPAREL": "May mặc, thời trang",
    "ARTS": "Nghệ thuật",
    "AUTOMOBILE": "Ô tô",
    "AVIATION": "Hàng không",
    "BANKING": "Ngân hàng",
    "BPO": "Dịch vụ thuê ngoài (BPO)",
    "BUSINESS-DEVELOPMENT": "Phát triển kinh doanh",
    "CHEF": "Đầu bếp, ẩm thực",
    "CONSTRUCTION": "Xây dựng",
    "CONSULTANT": "Tư vấn",
    "DESIGNER": "Thiết kế",
    "DIGITAL-MEDIA": "Truyền thông số",
    "ENGINEERING": "Kỹ thuật",
    "FINANCE": "Tài chính",
    "FITNESS": "Thể hình, thể thao",
    "HEALTHCARE": "Y tế, chăm sóc sức khỏe",
    "HR": "Nhân sự",
    "INFORMATION-TECHNOLOGY": "Công nghệ thông tin",
    "PUBLIC-RELATIONS": "Quan hệ công chúng",
    "SALES": "Bán hàng",
    "TEACHER": "Giáo dục",
}

# Khoảng trắng và dấu gạch dưới trong nhãn đều quy về dấu gạch ngang.
SEPARATOR_PATTERN = re.compile(r"[\s_]+")


# Đưa nhãn về đúng dạng chuẩn, ví dụ "information technology" thành
# "INFORMATION-TECHNOLOGY". Trả về None nếu nhãn không nằm trong danh sách.
def normalize_label(label: str | None) -> str | None:
    if not label:
        return None

    cleaned = SEPARATOR_PATTERN.sub("-", label.strip()).upper()

    return cleaned if cleaned in INDUSTRY_LABELS else None


# Tên tiếng Việt của một nhãn, nhãn lạ thì trả lại nguyên nhãn.
def label_display_name(label: str) -> str:
    return INDUSTRY_LABELS.get(label, label)
