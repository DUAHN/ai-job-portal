"""Kiểm thử module trích xuất thông tin có cấu trúc từ văn bản CV.

Toàn bộ văn bản CV trong file này đều là dữ liệu giả tạo ngay lúc chạy,
không dùng CV thật và không chứa thông tin cá nhân của ai.
"""

from app.cv_extract import (
    EXTRACTION_MODEL_NAME,
    MAX_SUMMARY_LENGTH,
    extract_from_text,
    normalize_for_match,
)


VIETNAMESE_CV = """NGUYEN VAN A
Email: ungvien.gia@example.com
Điện thoại: 0900 000 000

MỤC TIÊU NGHỀ NGHIỆP
Sinh viên năm cuối ngành Công nghệ thông tin, mong muốn trở thành
chuyên viên phân tích nghiệp vụ trong môi trường làm việc chuyên nghiệp.

HỌC VẤN
Trường Đại học Công nghệ ABC, Cử nhân Công nghệ thông tin
2021 - 2025
GPA 3.4/4.0

KINH NGHIỆM LÀM VIỆC
Công ty TNHH Phần mềm XYZ - Thực tập sinh phân tích nghiệp vụ
06/2024 - 09/2024
Thu thập yêu cầu người dùng và viết tài liệu đặc tả.
Vẽ sơ đồ use case và wireframe cho hai phân hệ.

KỸ NĂNG
Ngôn ngữ lập trình: Python, SQL
Công cụ: Figma, Jira, Excel
Kỹ năng mềm: Làm việc nhóm, Giao tiếp
"""

ENGLISH_CV = """TRAN THI B
Ha Noi | candidate.fake@example.com

PROFESSIONAL SUMMARY
Junior business analyst with one year of experience in requirement
analysis and documentation for web applications.

WORK EXPERIENCE
ABC Solutions Company | Business Analyst
01/2024 - Present
Gathered requirements from stakeholders and wrote user stories.

EDUCATION
DEF University | Bachelor of Information Technology
2019 - 2023

SKILLS
SQL, Power BI, Agile, Scrum, Communication
"""

CV_WITHOUT_SECTIONS = """Le Van C
Da Nang

Truong Dai hoc Bach Khoa, chuyen nganh Ky thuat phan mem, 2018 - 2022

Cong ty Co phan Cong nghe MNO, Lap trinh vien Java, 2022 - hien tai
Phat trien he thong quan ly kho bang Spring Boot va MySQL.
"""


# Văn bản rỗng vẫn phải trả về cấu trúc đầy đủ, không báo lỗi.
def test_empty_text_returns_empty_result():
    result = extract_from_text("")

    assert result["skills"] == []
    assert result["education"] == []
    assert result["experience"] == []
    assert result["professional_summary"] is None
    assert result["model_name"] == EXTRACTION_MODEL_NAME


# CV dạng ảnh không có chữ nên extracted_text là None.
def test_none_text_returns_empty_result():
    result = extract_from_text(None)

    assert result["skills"] == []
    assert result["professional_summary"] is None


# Văn bản chỉ có khoảng trắng cũng được coi như không có nội dung.
def test_blank_text_returns_empty_result():
    result = extract_from_text("   \n\n  \t ")

    assert result["education"] == []
    assert result["experience"] == []


# Mọi kết quả đều ghi tên phương pháp đang dùng.
def test_model_name_is_recorded():
    result = extract_from_text(VIETNAMESE_CV)

    assert result["model_name"] == EXTRACTION_MODEL_NAME


# CV tiếng Việt: lấy đúng kỹ năng trong mục kỹ năng và trong toàn văn bản.
def test_vietnamese_cv_skills():
    skills = extract_from_text(VIETNAMESE_CV)["skills"]

    assert "Python" in skills
    assert "SQL" in skills
    assert "Figma" in skills
    assert "Jira" in skills
    assert "Excel" in skills
    assert "Teamwork" in skills
    assert "Communication" in skills


# Kỹ năng nhắc ở mục khác cũng được nhận nhờ từ điển.
def test_skills_found_outside_skill_section():
    skills = extract_from_text(VIETNAMESE_CV)["skills"]

    assert "Use Case" in skills
    assert "Wireframe" in skills


# Kỹ năng không bị lặp lại dù xuất hiện nhiều lần.
def test_skills_have_no_duplicates():
    skills = extract_from_text(VIETNAMESE_CV)["skills"]

    keys = [normalize_for_match(skill) for skill in skills]

    assert len(keys) == len(set(keys))


# CV tiếng Việt: mục học vấn có tên trường, bằng cấp và thời gian.
def test_vietnamese_cv_education():
    education = extract_from_text(VIETNAMESE_CV)["education"]

    assert len(education) == 1

    entry = education[0]

    assert "Đại học Công nghệ ABC" in entry["institution"]
    assert "Cử nhân" in entry["degree"]
    assert entry["time_period"] == "2021 - 2025"


# CV tiếng Việt: mục kinh nghiệm có công ty, vị trí và mô tả.
def test_vietnamese_cv_experience():
    experience = extract_from_text(VIETNAMESE_CV)["experience"]

    assert len(experience) == 1

    entry = experience[0]

    assert "Công ty TNHH Phần mềm XYZ" in entry["company"]
    assert "Thực tập sinh" in entry["position"]
    assert entry["time_period"] == "06/2024 - 09/2024"
    assert "đặc tả" in entry["details"]


# Mục tiêu nghề nghiệp được dùng làm tóm tắt.
def test_vietnamese_cv_summary():
    summary = extract_from_text(VIETNAMESE_CV)["professional_summary"]

    assert summary is not None
    assert "phân tích nghiệp vụ" in summary
    assert "\n" not in summary


# CV tiếng Anh cũng nhận đúng các mục tương ứng.
def test_english_cv_sections():
    result = extract_from_text(ENGLISH_CV)

    assert len(result["education"]) == 1
    assert len(result["experience"]) == 1
    assert "DEF University" in result["education"][0]["institution"]
    assert "Bachelor" in result["education"][0]["degree"]
    assert "ABC Solutions Company" in result["experience"][0]["company"]
    assert "Business Analyst" in result["experience"][0]["position"]


# Khoảng thời gian kiểu "01/2024 - Present" vẫn đọc được.
def test_english_cv_time_period():
    experience = extract_from_text(ENGLISH_CV)["experience"]

    assert "present" in experience[0]["time_period"].lower()


# CV tiếng Anh: kỹ năng liệt kê trên cùng một dòng.
def test_english_cv_skills():
    skills = extract_from_text(ENGLISH_CV)["skills"]

    assert "SQL" in skills
    assert "Power BI" in skills
    assert "Agile" in skills
    assert "Scrum" in skills


# Mục Professional Summary được dùng làm tóm tắt.
def test_english_cv_summary():
    summary = extract_from_text(ENGLISH_CV)["professional_summary"]

    assert summary is not None
    assert "business analyst" in summary.lower()


# CV không có tiêu đề mục nào vẫn đoán được học vấn và kinh nghiệm.
def test_cv_without_sections():
    result = extract_from_text(CV_WITHOUT_SECTIONS)

    assert len(result["education"]) == 1
    assert "Dai hoc Bach Khoa" in result["education"][0]["institution"]
    assert len(result["experience"]) == 1
    assert "MNO" in result["experience"][0]["company"]


# CV không dấu vẫn nhận được kỹ năng nhờ so khớp bỏ dấu.
def test_cv_without_accents_still_finds_skills():
    skills = extract_from_text(CV_WITHOUT_SECTIONS)["skills"]

    assert "Java" in skills
    assert "Spring Boot" in skills
    assert "MySQL" in skills


# CV chỉ có mục kỹ năng thì hai mục còn lại rỗng chứ không lỗi.
def test_cv_with_only_skills_section():
    text = "KỸ NĂNG\nPython, FastAPI, Docker"

    result = extract_from_text(text)

    assert "Python" in result["skills"]
    assert "FastAPI" in result["skills"]
    assert result["education"] == []
    assert result["experience"] == []


# CV thiếu mục kinh nghiệm, ví dụ sinh viên mới ra trường.
def test_cv_without_experience_section():
    text = (
        "HỌC VẤN\n"
        "Trường Đại học Kinh tế, Cử nhân Hệ thống thông tin quản lý\n"
        "2020 - 2024\n"
    )

    result = extract_from_text(text)

    assert len(result["education"]) == 1
    assert result["experience"] == []


# Văn bản lộn xộn không theo khuôn mẫu nào thì trả về kết quả rỗng an toàn.
def test_unstructured_text_is_safe():
    text = "abc def ghi\n123456\n!!!???"

    result = extract_from_text(text)

    assert result["education"] == []
    assert result["experience"] == []
    assert isinstance(result["skills"], list)


# Nhiều mục kinh nghiệm liên tiếp được tách riêng.
def test_multiple_experience_entries():
    text = (
        "KINH NGHIỆM\n"
        "Công ty TNHH Một - Lập trình viên\n"
        "01/2022 - 12/2022\n"
        "Viết API bằng Django.\n"
        "\n"
        "Công ty Cổ phần Hai - Chuyên viên phân tích nghiệp vụ\n"
        "01/2023 - 06/2024\n"
        "Phân tích yêu cầu và vẽ sơ đồ BPMN.\n"
    )

    experience = extract_from_text(text)["experience"]

    assert len(experience) == 2
    assert experience[0]["time_period"] == "01/2022 - 12/2022"
    assert experience[1]["time_period"] == "01/2023 - 06/2024"


# Tóm tắt luôn bị cắt ngắn để không làm phình bản ghi.
def test_summary_is_limited():
    text = "TÓM TẮT\n" + ("Chuyên viên phân tích nghiệp vụ. " * 60)

    summary = extract_from_text(text)["professional_summary"]

    assert summary is not None
    assert len(summary) <= MAX_SUMMARY_LENGTH


# Không có mục tóm tắt và đầu CV chỉ có thông tin liên hệ thì để trống.
def test_summary_is_none_when_only_contact_lines():
    text = (
        "NGUYEN VAN D\n"
        "Email: lienhe.gia@example.com\n"
        "Điện thoại: 0912 345 678\n"
        "\n"
        "KỸ NĂNG\n"
        "Python\n"
    )

    assert extract_from_text(text)["professional_summary"] is None


# Kết quả phải là kiểu dữ liệu lưu được vào cột JSON.
def test_result_types_are_json_friendly():
    result = extract_from_text(VIETNAMESE_CV)

    assert all(isinstance(skill, str) for skill in result["skills"])

    for entry in result["education"]:
        assert set(entry) == {
            "institution",
            "degree",
            "time_period",
            "details",
        }
        assert all(isinstance(value, str) for value in entry.values())

    for entry in result["experience"]:
        assert set(entry) == {
            "position",
            "company",
            "time_period",
            "details",
        }
        assert all(isinstance(value, str) for value in entry.values())


# Dòng chỉ ghi thời gian không bị lặp lại trong phần mô tả.
def test_details_do_not_repeat_time_period():
    result = extract_from_text(VIETNAMESE_CV)

    assert "2021 - 2025" not in result["education"][0]["details"]
    assert "GPA" in result["education"][0]["details"]
    assert "06/2024" not in result["experience"][0]["details"]
