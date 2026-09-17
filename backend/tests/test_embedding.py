"""Kiểm thử phần sinh vector và đo độ tương đồng văn bản.

Các test chạy ở chế độ dự phòng (không tải mô hình) nên nhanh và không
cần mạng. Dữ liệu đều là văn bản giả viết ngay trong test.
"""

from app import embedding


CV_TEXT = """
Lập trình viên Python với hai năm kinh nghiệm xây dựng API.
Thành thạo FastAPI, SQLAlchemy và PostgreSQL.
"""

SIMILAR_JOB_TEXT = """
Tuyển lập trình viên Python làm việc với FastAPI và SQLAlchemy,
xây dựng API cho hệ thống nội bộ.
"""

DIFFERENT_JOB_TEXT = """
Tuyển đầu bếp món Âu cho nhà hàng, có kinh nghiệm làm bánh
và quản lý kho nguyên liệu tươi sống.
"""


def test_ten_cach_tinh_du_phong_khi_tat_mo_hinh():
    embedding.reset_model_cache()

    assert embedding.get_model_name() == embedding.FALLBACK_MODEL_NAME


def test_van_ban_giong_het_nhau_cho_diem_cao():
    score = embedding.similarity(CV_TEXT, CV_TEXT)

    assert score > 0.99


def test_van_ban_lien_quan_cho_diem_cao_hon_van_ban_khong_lien_quan():
    similar = embedding.similarity(CV_TEXT, SIMILAR_JOB_TEXT)
    different = embedding.similarity(CV_TEXT, DIFFERENT_JOB_TEXT)

    assert similar > different


def test_diem_luon_nam_trong_khoang_0_den_1():
    scores = embedding.similarity_scores(
        CV_TEXT,
        [SIMILAR_JOB_TEXT, DIFFERENT_JOB_TEXT, CV_TEXT],
    )

    assert len(scores) == 3
    assert all(0.0 <= score <= 1.0 for score in scores)


def test_van_ban_rong_cho_diem_bang_khong():
    assert embedding.similarity("", CV_TEXT) == 0.0
    assert embedding.similarity(CV_TEXT, "") == 0.0
    assert embedding.similarity(None, CV_TEXT) == 0.0
    assert embedding.similarity(CV_TEXT, "   \n  ") == 0.0


def test_danh_sach_rong_tra_ve_danh_sach_rong():
    assert embedding.similarity_scores(CV_TEXT, []) == []


def test_giu_dung_thu_tu_va_so_luong_ket_qua():
    targets = [DIFFERENT_JOB_TEXT, "", SIMILAR_JOB_TEXT]
    scores = embedding.similarity_scores(CV_TEXT, targets)

    assert len(scores) == len(targets)
    assert scores[1] == 0.0
    assert scores[2] > scores[0]


def test_khong_phan_biet_chu_hoa_va_dau_tieng_viet():
    with_marks = "Lập trình viên Python, thành thạo FastAPI"
    without_marks = "LAP TRINH VIEN PYTHON, THANH THAO FASTAPI"

    assert embedding.similarity(with_marks, without_marks) > 0.99


def test_van_ban_qua_dai_van_tinh_duoc():
    long_text = CV_TEXT * 5000

    score = embedding.similarity(long_text, SIMILAR_JOB_TEXT)

    assert 0.0 <= score <= 1.0
    assert len(embedding.clean_input(long_text)) <= embedding.MAX_INPUT_LENGTH
