"""Kiểm thử phần đọc yêu cầu kỹ năng từ tin tuyển dụng.

Mọi tin tuyển dụng trong test đều là dữ liệu giả viết ngay tại chỗ.
"""

from app.job_skills import MAX_JOB_SKILLS, build_job_text, extract_job_skills
from app.skill_dictionary import SKILL_ALIASES


REQUIREMENTS = """
- Thành thạo Python và FastAPI
- Có kinh nghiệm với SQL, Docker
- Ưu tiên ứng viên biết React
"""

DESCRIPTION = """
Tham gia xây dựng hệ thống nội bộ của công ty bằng Python,
làm việc cùng đội ngũ phát triển và kiểm thử.
"""


def test_doc_duoc_ky_nang_tu_phan_yeu_cau():
    skills = extract_job_skills(REQUIREMENTS)

    assert "Python" in skills
    assert "FastAPI" in skills
    assert "SQL" in skills
    assert "Docker" in skills
    assert "React" in skills


def test_doc_them_ky_nang_tu_phan_mo_ta():
    skills = extract_job_skills("Chăm chỉ, ham học hỏi", DESCRIPTION)

    assert "Python" in skills


def test_khong_tra_ve_ky_nang_trung_nhau():
    skills = extract_job_skills(
        "Python, python, PYTHON",
        "Sử dụng Python hằng ngày",
    )

    assert skills.count("Python") == 1


def test_tin_khong_neu_cong_nghe_nao_tra_ve_danh_sach_rong():
    skills = extract_job_skills(
        "Chăm chỉ, trung thực, chịu được áp lực công việc",
    )

    assert skills == []


def test_van_ban_rong_hoac_none_khong_gay_loi():
    assert extract_job_skills(None) == []
    assert extract_job_skills("") == []
    assert extract_job_skills(None, None) == []


def test_chi_nhan_ky_nang_co_trong_tu_dien():
    skills = extract_job_skills("Chăm chỉ, trung thực, thành thạo Python")

    assert skills == ["Python"]


def test_gioi_han_so_ky_nang_tra_ve():
    long_requirements = ", ".join(SKILL_ALIASES) * 3

    assert len(extract_job_skills(long_requirements)) <= MAX_JOB_SKILLS


def test_gom_cac_phan_cua_tin_thanh_mot_chuoi():
    text = build_job_text("Lập trình viên Python", DESCRIPTION, REQUIREMENTS)

    assert "Lập trình viên Python" in text
    assert "FastAPI" in text
    assert text.strip() == text


def test_gom_van_ban_bo_qua_phan_con_thieu():
    text = build_job_text("Chỉ có tiêu đề", None, None)

    assert text == "Chỉ có tiêu đề"
