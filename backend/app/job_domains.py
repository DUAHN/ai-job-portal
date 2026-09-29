"""Nhóm nghề của tin tuyển dụng theo bộ VietJobs và ánh xạ sang ngành của CV.

VietJobs chia tin tuyển dụng thành 16 nhóm nghề, còn mô hình phân loại CV dùng
24 ngành của Kaggle Resume Dataset. Mỗi nhóm nghề được ánh xạ sang một tập
ngành của CV mà nhóm đó bao trùm. Bảng này được dùng chung cho:

  ml/evaluate_job_classification.py   đo mô hình CV khi đoán ngành của tin
  ml/train_job_classifier.py          huấn luyện mô hình riêng cho tin
  app/industry_filter.py              lọc tin theo ngành của CV

Tập ngành rỗng nghĩa là nhóm nghề không có ngành CV tương ứng (Logistics,
Ngôn ngữ, Nghề khác).
"""

import unicodedata


# Nhóm nghề của VietJobs: (mã, tên, từ khóa nhận diện, tập ngành chấp nhận).
# Cột category của VietJobs là chuỗi tiếng Việt nối bằng dấu gạch dưới, ví dụ
# "nông_nghiệp_năng_lượng_môi_trường". Từ khóa được so ở dạng bỏ dấu và thử
# theo đúng thứ tự dưới đây, nên nhóm "Thiết kế, nghệ thuật, truyền thông báo
# chí" phải đứng trước nhóm "Marketing, truyền thông".
# Tập ngành rỗng nghĩa là không có ngành tương ứng, nhóm bị loại khỏi đánh giá.
VIETJOBS_DOMAINS = (
    ("it", "Công nghệ thông tin, kỹ thuật số",
     ("cong_nghe_thong_tin",), ("INFORMATION-TECHNOLOGY",)),
    ("electrical", "Điện, điện tử, viễn thông",
     ("dien_tu", "vien_thong"), ("ENGINEERING",)),
    ("design", "Thiết kế, nghệ thuật, giải trí, báo chí",
     ("thiet_ke", "nghe_thuat", "giai_tri", "bao_chi"), ("DESIGNER", "ARTS", "DIGITAL-MEDIA")),
    ("marketing", "Marketing, truyền thông, quảng cáo",
     ("marketing", "quang_cao", "truyen_thong"), ("DIGITAL-MEDIA", "PUBLIC-RELATIONS")),
    ("finance", "Tài chính, kế toán, ngân hàng, bảo hiểm",
     ("tai_chinh", "ke_toan", "ngan_hang", "bao_hiem"), ("FINANCE", "ACCOUNTANT", "BANKING")),
    ("sales", "Kinh doanh, bán hàng, chăm sóc khách hàng",
     ("kinh_doanh", "ban_hang", "khach_hang"), ("SALES", "BUSINESS-DEVELOPMENT", "BPO")),
    ("manufacturing", "Sản xuất, lao động phổ thông, cơ khí",
     ("san_xuat", "co_khi", "lao_dong"), ("ENGINEERING", "AUTOMOBILE", "APPAREL")),
    ("tourism", "Du lịch, nhà hàng khách sạn, dịch vụ",
     ("du_lich", "nha_hang", "khach_san"), ("CHEF", "AVIATION", "FITNESS")),
    ("hr_legal", "Nhân sự, hành chính, pháp lý, tư vấn",
     ("nhan_su", "hanh_chinh", "phap_ly", "phap_luat", "luat"), ("HR", "ADVOCATE", "CONSULTANT")),
    ("construction", "Xây dựng, kiến trúc, bất động sản",
     ("xay_dung", "kien_truc", "bat_dong_san"), ("CONSTRUCTION",)),
    ("education", "Giáo dục, đào tạo, nghiên cứu",
     ("giao_duc", "dao_tao"), ("TEACHER",)),
    ("healthcare", "Y tế, dược phẩm, công nghệ sinh học",
     ("y_te", "duoc_pham", "suc_khoe"), ("HEALTHCARE",)),
    ("agriculture", "Nông nghiệp, năng lượng, môi trường",
     ("nong_nghiep", "nang_luong", "moi_truong"), ("AGRICULTURE",)),
    ("logistics", "Logistics, vận tải, chuỗi cung ứng",
     ("logistics", "van_tai", "chuoi_cung_ung", "kho_van"), ()),
    ("languages", "Ngôn ngữ, biên phiên dịch",
     ("ngon_ngu", "bien_dich", "phien_dich"), ()),
    ("other", "Nghề khác",
     ("khac",), ()),
)

DOMAIN_NAMES = {code: name for code, name, _keys, _labels in VIETJOBS_DOMAINS}
DOMAIN_LABELS = {code: set(labels) for code, _name, _keys, labels in VIETJOBS_DOMAINS}


# Bỏ dấu, viết thường, đổi khoảng trắng và gạch nối thành gạch dưới.
def normalize_category(category: str | None) -> str:
    text = (category or "").strip().lower().replace("đ", "d")
    text = "".join(
        character
        for character in unicodedata.normalize("NFD", text)
        if not unicodedata.combining(character)
    )

    for separator in (" ", "-", ",", "&", "/"):
        text = text.replace(separator, "_")

    while "__" in text:
        text = text.replace("__", "_")

    return text.strip("_")


# Mã nhóm nghề của một giá trị category, None nếu không nhận ra.
def map_category(category: str | None) -> str | None:
    key = f"_{normalize_category(category)}_"

    if key == "__":
        return None

    for code, _name, keywords, _labels in VIETJOBS_DOMAINS:
        if any(f"_{keyword}_" in key for keyword in keywords):
            return code

    return None


# Nhóm nghề có ngành CV tương ứng hay không.
def is_evaluated(domain: str | None) -> bool:
    return bool(domain and DOMAIN_LABELS.get(domain))


# Tên hiển thị của một nhóm nghề, mã lạ thì trả lại nguyên mã.
def domain_display_name(domain: str) -> str:
    return DOMAIN_NAMES.get(domain, domain)


# Các ngành CV ứng với một danh sách nhóm nghề. None nghĩa là một trong các
# nhóm không có ngành CV tương ứng, khi đó bộ lọc luôn giữ tin.
def cv_labels_for_domains(domains: list[str]) -> set[str] | None:
    labels: set[str] = set()

    for domain in domains:
        accepted = DOMAIN_LABELS.get(domain, set())

        if not accepted:
            return None

        labels |= accepted

    return labels
