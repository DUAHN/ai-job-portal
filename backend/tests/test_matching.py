"""Kiểm thử phần chấm điểm phù hợp giữa CV và tin tuyển dụng.

Các test chạy ở chế độ không tải mô hình (xem conftest.py) nên nhanh và
không cần mạng. Toàn bộ CV và tin tuyển dụng đều là dữ liệu giả.
"""

from app import matching


CV_TEXT = """
Nguyễn Văn A
Lập trình viên backend

KỸ NĂNG
Python, FastAPI, SQL, Git

KINH NGHIỆM
Công ty TNHH ABC | Lập trình viên | 01/2023 - hiện tại
Xây dựng API cho hệ thống quản lý nội bộ bằng Python và FastAPI.
"""

CV_SKILLS = ["Python", "FastAPI", "SQL", "Git"]

MATCHING_JOB = {
    "title": "Lập trình viên Python",
    "description": "Xây dựng API cho hệ thống nội bộ bằng Python.",
    "requirements": "Thành thạo Python, FastAPI. Biết SQL và Git.",
}

UNRELATED_JOB = {
    "title": "Đầu bếp món Âu",
    "description": "Chế biến món ăn theo thực đơn nhà hàng.",
    "requirements": "Có chứng chỉ nấu ăn, kinh nghiệm làm bánh.",
}

PARTIAL_JOB = {
    "title": "Lập trình viên Java",
    "description": "Phát triển hệ thống ngân hàng.",
    "requirements": "Thành thạo Java, Spring Boot. Biết SQL.",
}


def match(job):
    return matching.match_cv_with_job(
        CV_TEXT,
        CV_SKILLS,
        job["title"],
        job["description"],
        job["requirements"],
    )


def test_ket_qua_co_du_cac_truong():
    result = match(MATCHING_JOB)

    assert set(result) == {
        "semantic_score",
        "skill_score",
        "overall_score",
        "matched_skills",
        "missing_skills",
        "model_name",
    }
    assert result["model_name"]


def test_diem_nam_trong_khoang_0_den_100():
    for job in (MATCHING_JOB, UNRELATED_JOB, PARTIAL_JOB):
        result = match(job)

        assert 0 <= result["semantic_score"] <= 100
        assert 0 <= result["skill_score"] <= 100
        assert 0 <= result["overall_score"] <= 100


def test_tin_dung_nganh_cho_diem_cao_hon_tin_khac_nganh():
    assert match(MATCHING_JOB)["overall_score"] > match(UNRELATED_JOB)[
        "overall_score"
    ]


def test_ky_nang_khop_va_ky_nang_con_thieu():
    result = match(PARTIAL_JOB)

    assert "SQL" in result["matched_skills"]
    assert "Java" in result["missing_skills"]
    assert "Spring Boot" in result["missing_skills"]
    assert "SQL" not in result["missing_skills"]


def test_khop_du_ky_nang_thi_diem_ky_nang_bang_100():
    result = matching.match_cv_with_job(
        CV_TEXT,
        CV_SKILLS,
        "Lập trình viên Python",
        "",
        "Yêu cầu: Python, FastAPI",
    )

    assert result["skill_score"] == 100.0
    assert result["missing_skills"] == []


def test_khong_khop_ky_nang_nao_thi_diem_ky_nang_bang_0():
    result = matching.match_cv_with_job(
        CV_TEXT,
        CV_SKILLS,
        "Lập trình viên Java",
        "",
        "Yêu cầu: Java, Spring Boot",
    )

    assert result["skill_score"] == 0.0
    assert result["matched_skills"] == []


def test_tin_khong_neu_cong_nghe_thi_lay_theo_diem_ngu_nghia():
    result = matching.match_cv_with_job(
        CV_TEXT,
        CV_SKILLS,
        "Nhân viên kinh doanh",
        "Tìm kiếm khách hàng mới.",
        "Chăm chỉ, chịu được áp lực.",
    )

    assert result["skill_score"] == 0.0
    assert result["overall_score"] == result["semantic_score"]


def test_cv_chua_trich_xuat_ky_nang_van_cham_duoc_diem_ngu_nghia():
    result = matching.match_cv_with_job(
        CV_TEXT,
        [],
        MATCHING_JOB["title"],
        MATCHING_JOB["description"],
        MATCHING_JOB["requirements"],
    )

    assert result["semantic_score"] > 0
    assert result["skill_score"] == 0.0
    assert result["matched_skills"] == []
    assert result["missing_skills"]


def test_cv_khong_co_chu_va_khong_co_ky_nang_cho_diem_bang_0():
    result = matching.match_cv_with_job(
        None,
        None,
        MATCHING_JOB["title"],
        MATCHING_JOB["description"],
        MATCHING_JOB["requirements"],
    )

    assert result["semantic_score"] == 0.0
    assert result["skill_score"] == 0.0
    assert result["overall_score"] == 0.0
    assert result["matched_skills"] == []
    assert result["missing_skills"]


def test_cv_khong_co_chu_nhung_con_ky_nang_van_cham_duoc():
    result = matching.match_cv_with_job(
        "",
        CV_SKILLS,
        MATCHING_JOB["title"],
        MATCHING_JOB["description"],
        MATCHING_JOB["requirements"],
    )

    assert result["skill_score"] > 0
    assert result["overall_score"] > 0


def test_cham_nhieu_tin_cung_luc_dung_thu_tu():
    results = matching.match_cv_with_jobs(
        CV_TEXT,
        CV_SKILLS,
        [MATCHING_JOB, UNRELATED_JOB, PARTIAL_JOB],
    )

    assert len(results) == 3
    assert results[0]["overall_score"] > results[1]["overall_score"]


def test_cham_nhieu_tin_cho_ket_qua_giong_cham_tung_tin():
    batch = matching.match_cv_with_jobs(CV_TEXT, CV_SKILLS, [MATCHING_JOB])
    single = match(MATCHING_JOB)

    assert batch[0]["skill_score"] == single["skill_score"]
    assert batch[0]["matched_skills"] == single["matched_skills"]


def test_danh_sach_tin_rong_tra_ve_danh_sach_rong():
    assert matching.match_cv_with_jobs(CV_TEXT, CV_SKILLS, []) == []


def test_ky_nang_viet_hoa_thuong_khac_nhau_van_khop():
    result = matching.match_cv_with_job(
        CV_TEXT,
        ["python", "fastapi"],
        "Lập trình viên",
        "",
        "Yêu cầu: Python, FastAPI",
    )

    assert result["skill_score"] == 100.0
