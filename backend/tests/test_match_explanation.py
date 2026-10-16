"""Kiểm thử phần dựng câu lệnh và làm sạch lời giải thích.

Dữ liệu ở đây đều là dữ liệu giả, không có CV thật.
"""

from app import config, score_weights
from app import match_explanation as me


def make_input(**overrides) -> me.ExplanationInput:
    values = {
        "overall_score": 72.4,
        "semantic_score": 70.0,
        "skill_score": 75.6,
        "matched_skills": ["Python", "SQL"],
        "missing_skills": ["Docker"],
        "cv_industry": "Công nghệ thông tin",
        "job_industry": "Công nghệ thông tin",
        "cv_summary": "Lập trình viên backend.",
        "job_title": "Lập trình viên Python",
        "job_requirements": "Python, SQL, Docker",
    }
    values.update(overrides)

    return me.ExplanationInput(**values)


def test_muc_phu_hop_cung_nguong_voi_giao_dien():
    assert me.score_level(90) == "Rất phù hợp"
    assert me.score_level(80) == "Rất phù hợp"
    assert me.score_level(79.9) == "Phù hợp"
    assert me.score_level(60) == "Phù hợp"
    assert me.score_level(59.9) == "Phù hợp một phần"
    assert me.score_level(40) == "Phù hợp một phần"
    assert me.score_level(39.9) == "Ít phù hợp"


def test_xoa_ho_ten_ca_co_dau_va_khong_dau():
    text = "Nguyễn Văn An - NGUYEN VAN AN - nguyen  van an làm backend"

    result = me.remove_personal_values(text, ["Nguyễn Văn An"])

    assert result.split() == ["-", "-", "làm", "backend"]


def test_bo_qua_gia_tri_ca_nhan_qua_ngan():
    assert me.remove_personal_values("An toàn", ["An"]) == "An toàn"


def test_lam_sach_bo_email_so_dien_thoai_link_va_cat_do_dai():
    text = (
        "Liên hệ a.b@example.com, 0912 345 678, https://example.com/cv. "
        + "Kinh nghiệm " * 200
    )

    result = me.sanitize_text(text, [], 100)

    assert "@" not in result
    assert "0912" not in result
    assert "example.com" not in result
    assert len(result) <= 100


def test_chon_vi_tri_va_bang_cap_khong_lay_ten_cong_ty_hay_truong():
    experience = [{"position": "Thực tập sinh", "company": "Công ty XYZ"}]
    education = [{"degree": "Cử nhân CNTT", "institution": "Đại học ABC"}]

    assert me.pick_positions(experience) == ["Thực tập sinh"]
    assert me.pick_degrees(education) == ["Cử nhân CNTT"]
    assert me.pick_positions(None) == []


def test_danh_sach_bo_trung_bo_rong_va_gioi_han_so_muc():
    items = ["A1", "", "A1", "B2", "C3", "D4"]

    assert me.sanitize_items(items, []) == ["A1", "B2", "C3"]


def test_cau_lenh_chua_diem_ky_nang_va_nganh():
    prompt = me.build_user_prompt(make_input())

    assert "Điểm tổng: 72/100 (Phù hợp)" in prompt
    assert "Mức khớp kỹ năng: 76/100" in prompt
    assert "Kỹ năng đã khớp: Python, SQL" in prompt
    assert "Kỹ năng còn thiếu: Docker" in prompt
    assert "Nhóm ngành của CV: Công nghệ thông tin" in prompt
    assert "Yêu cầu: Python, SQL, Docker" in prompt


def test_cau_lenh_dung_ti_le_mac_dinh_khi_khong_co_file_trong_so(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(config, "SCORE_WEIGHTS_PATH", tmp_path / "khong_co.json")
    monkeypatch.setattr(config, "SCORE_WEIGHTS_ENABLED", True)
    score_weights.reset_cache()

    prompt = me.build_user_prompt(make_input())

    score_weights.reset_cache()
    assert (
        "Cách tính: điểm tổng = 60% mức giống nội dung + 40% mức khớp kỹ năng"
        in prompt
    )


def test_cau_lenh_dung_trong_so_dang_ap_dung(monkeypatch):
    monkeypatch.setattr(score_weights, "get_weights", lambda: (0.8, 0.2))

    # 0,8 * 70 + 0,2 * 75,6 = 71,12
    prompt = me.build_user_prompt(make_input(overall_score=71.1))

    assert (
        "Cách tính: điểm tổng = 80% mức giống nội dung + 20% mức khớp kỹ năng"
        in prompt
    )
    assert "60%" not in prompt


def test_cau_lenh_ghi_ti_le_mac_dinh_khi_diem_luu_tinh_theo_60_40(monkeypatch):
    monkeypatch.setattr(score_weights, "get_weights", lambda: (0.8, 0.2))

    # 0,6 * 70 + 0,4 * 75,6 = 72,24: điểm tự tính bằng tỉ lệ mặc định
    prompt = me.build_user_prompt(make_input(overall_score=72.2))

    assert "điểm tổng = 60% mức giống nội dung + 40% mức khớp kỹ năng" in prompt


def test_cau_lenh_ghi_chi_theo_ngu_nghia_khi_tin_khong_co_ky_nang(monkeypatch):
    monkeypatch.setattr(score_weights, "get_weights", lambda: (0.8, 0.2))

    prompt = me.build_user_prompt(
        make_input(
            overall_score=70.0,
            skill_score=0.0,
            matched_skills=[],
            missing_skills=[],
        )
    )

    assert "điểm tổng chỉ theo mức giống nội dung" in prompt
    assert "80%" not in prompt


def test_cau_lenh_ghi_ro_khi_thieu_du_lieu():
    prompt = me.build_user_prompt(
        make_input(
            matched_skills=[],
            missing_skills=[],
            cv_industry=None,
            cv_summary="",
        )
    )

    assert "Kỹ năng đã khớp: không có" in prompt
    assert "Nhóm ngành của CV: chưa xác định" in prompt
    assert "Tóm tắt: không có" in prompt


def test_lam_sach_loi_giai_thich_bo_markdown_va_gach_dau_dong():
    text = "**Bạn khá phù hợp.**\n- Có Python.\n- Thiếu Docker."

    result = me.clean_explanation(text)

    assert result == "Bạn khá phù hợp. Có Python. Thiếu Docker."


def test_loi_giai_thich_qua_ngan_hoac_rong_bi_bo():
    assert me.clean_explanation(None) is None
    assert me.clean_explanation("   ") is None
    assert me.clean_explanation("Ok.") is None


def test_loi_giai_thich_qua_dai_bi_cat_o_cuoi_cau():
    text = "Câu giải thích khá dài cho ứng viên. " * 100

    result = me.clean_explanation(text)

    assert len(result) <= me.MAX_EXPLANATION_LENGTH
    assert result.endswith(".")


def test_loi_giai_thich_bi_loc_thong_tin_ca_nhan_neu_lot_vao():
    text = "Bạn Nguyen Van A (a@example.com) phù hợp với vị trí này."

    result = me.clean_explanation(text, ["Nguyen Van A"])

    assert "Nguyen" not in result
    assert "@" not in result
