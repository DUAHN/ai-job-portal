"""Danh sách nhóm ngành dùng cho mô hình phân loại CV.

Nhãn giữ nguyên 43 nhóm của bộ ResumeAtlas công khai trên Hugging Face
(ahmedheakl/resume-atlas), để kết quả so sánh được với các nghiên cứu khác
dùng cùng bộ dữ liệu. Mỗi nhãn có thêm tên tiếng Việt để hiển thị trên giao
diện.

Nhiều nhãn của bộ dữ liệu là vai trò lập trình hoặc dữ liệu rất gần nhau
(Java, .NET, SQL, ETL...), nên mô hình dễ nhầm giữa chúng. Vì vậy các nhãn
được gom thành nhóm cha (INDUSTRY_GROUPS). Bộ lọc tin tuyển dụng so khớp ở mức
nhóm cha, còn nhãn chi tiết vẫn được hiện cho người dùng.

Đây là nguồn nhãn duy nhất cho cả script chuẩn bị dữ liệu, script huấn luyện
và module dự đoán.
"""

import re


# Mã nhãn (viết hoa, nối bằng dấu gạch ngang từ tên nhóm trong bộ dữ liệu) và
# tên tiếng Việt tương ứng.
INDUSTRY_LABELS: dict[str, str] = {
    "ACCOUNTANT": "Kế toán",
    "ADVOCATE": "Luật",
    "AGRICULTURE": "Nông nghiệp",
    "APPAREL": "May mặc, thời trang",
    "ARCHITECTURE": "Kiến trúc",
    "ARTS": "Nghệ thuật",
    "AUTOMOBILE": "Ô tô",
    "AVIATION": "Hàng không",
    "BANKING": "Ngân hàng",
    "BLOCKCHAIN": "Blockchain",
    "BPO": "Dịch vụ thuê ngoài (BPO)",
    "BUILDING-AND-CONSTRUCTION": "Xây dựng",
    "BUSINESS-ANALYST": "Phân tích nghiệp vụ",
    "CIVIL-ENGINEER": "Kỹ sư dân dụng",
    "CONSULTANT": "Tư vấn",
    "DATA-SCIENCE": "Khoa học dữ liệu",
    "DATABASE": "Cơ sở dữ liệu",
    "DESIGNING": "Thiết kế",
    "DEVOPS": "DevOps",
    "DIGITAL-MEDIA": "Truyền thông số",
    "DOTNET-DEVELOPER": "Lập trình .NET",
    "EDUCATION": "Giáo dục",
    "ELECTRICAL-ENGINEERING": "Kỹ thuật điện",
    "ETL-DEVELOPER": "Lập trình ETL",
    "FINANCE": "Tài chính",
    "FOOD-AND-BEVERAGES": "Ẩm thực, đồ uống",
    "HEALTH-AND-FITNESS": "Y tế, sức khỏe, thể hình",
    "HUMAN-RESOURCES": "Nhân sự",
    "INFORMATION-TECHNOLOGY": "Công nghệ thông tin",
    "JAVA-DEVELOPER": "Lập trình Java",
    "MANAGEMENT": "Quản lý",
    "MECHANICAL-ENGINEER": "Kỹ sư cơ khí",
    "NETWORK-SECURITY-ENGINEER": "Kỹ sư an ninh mạng",
    "OPERATIONS-MANAGER": "Quản lý vận hành",
    "PMO": "Quản lý dự án (PMO)",
    "PUBLIC-RELATIONS": "Quan hệ công chúng",
    "PYTHON-DEVELOPER": "Lập trình Python",
    "REACT-DEVELOPER": "Lập trình React",
    "SALES": "Bán hàng",
    "SAP-DEVELOPER": "Lập trình SAP",
    "SQL-DEVELOPER": "Lập trình SQL",
    "TESTING": "Kiểm thử phần mềm",
    "WEB-DESIGNING": "Thiết kế web",
}

# Nhóm cha: mã nhóm -> (tên tiếng Việt, các nhãn thuộc nhóm). Mỗi nhãn thuộc
# đúng một nhóm.
INDUSTRY_GROUPS: dict[str, tuple[str, tuple[str, ...]]] = {
    "it": ("Công nghệ thông tin", (
        "INFORMATION-TECHNOLOGY", "PYTHON-DEVELOPER", "JAVA-DEVELOPER",
        "DOTNET-DEVELOPER", "REACT-DEVELOPER", "WEB-DESIGNING",
        "SAP-DEVELOPER", "DEVOPS", "TESTING", "NETWORK-SECURITY-ENGINEER",
        "BLOCKCHAIN",
    )),
    "data": ("Dữ liệu", (
        "DATA-SCIENCE", "SQL-DEVELOPER", "DATABASE", "ETL-DEVELOPER",
    )),
    "engineering": ("Kỹ thuật điện, cơ khí", (
        "ELECTRICAL-ENGINEERING", "MECHANICAL-ENGINEER",
    )),
    "construction": ("Xây dựng, kiến trúc", (
        "BUILDING-AND-CONSTRUCTION", "CIVIL-ENGINEER", "ARCHITECTURE",
    )),
    "design": ("Thiết kế, nghệ thuật", ("DESIGNING", "ARTS")),
    "media": ("Truyền thông", ("DIGITAL-MEDIA", "PUBLIC-RELATIONS")),
    "finance": ("Tài chính, kế toán, ngân hàng", (
        "FINANCE", "BANKING", "ACCOUNTANT",
    )),
    "sales": ("Bán hàng, dịch vụ khách hàng", ("SALES", "BPO")),
    "consulting": ("Tư vấn, phân tích nghiệp vụ", (
        "CONSULTANT", "BUSINESS-ANALYST",
    )),
    "management": ("Quản lý, điều hành", (
        "MANAGEMENT", "OPERATIONS-MANAGER", "PMO",
    )),
    "hr": ("Nhân sự", ("HUMAN-RESOURCES",)),
    "legal": ("Pháp lý", ("ADVOCATE",)),
    "education": ("Giáo dục", ("EDUCATION",)),
    "healthcare": ("Y tế, sức khỏe", ("HEALTH-AND-FITNESS",)),
    "food": ("Ẩm thực", ("FOOD-AND-BEVERAGES",)),
    "agriculture": ("Nông nghiệp", ("AGRICULTURE",)),
    "manufacturing": ("Sản xuất ô tô, may mặc", ("AUTOMOBILE", "APPAREL")),
    "aviation": ("Hàng không", ("AVIATION",)),
}

# Nhãn -> mã nhóm cha.
LABEL_GROUPS: dict[str, str] = {
    label: group
    for group, (_name, labels) in INDUSTRY_GROUPS.items()
    for label in labels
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


# Mã nhóm cha của một nhãn, nhãn lạ thì trả về None.
def group_of(label: str) -> str | None:
    return LABEL_GROUPS.get(label)


# Tên tiếng Việt của một nhóm cha, mã lạ thì trả lại nguyên mã.
def group_display_name(group: str) -> str:
    return INDUSTRY_GROUPS[group][0] if group in INDUSTRY_GROUPS else group


# Mọi nhãn thuộc các nhóm cha đã cho.
def labels_in_groups(groups: list[str] | tuple[str, ...] | set[str]) -> set[str]:
    return {
        label
        for group in groups
        if group in INDUSTRY_GROUPS
        for label in INDUSTRY_GROUPS[group][1]
    }


# Mở rộng một tập nhãn thành mọi nhãn cùng nhóm cha với chúng. Nhãn không có
# nhóm cha được giữ nguyên.
def expand_to_groups(labels: set[str]) -> set[str]:
    groups = {LABEL_GROUPS[label] for label in labels if label in LABEL_GROUPS}
    unknown = {label for label in labels if label not in LABEL_GROUPS}

    return labels_in_groups(groups) | unknown
