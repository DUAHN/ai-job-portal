"""Kiểm thử API đề xuất việc làm phù hợp với CV hiện tại.

Mọi CV và tin tuyển dụng ở đây đều là dữ liệu giả tạo trong test,
không dùng CV thật và không chứa dữ liệu cá nhân của ai.
"""

from sqlalchemy import select

from app.models import JobMatch
from tests.helpers import (
    build_pdf_bytes,
    create_admin,
    create_candidate,
    create_employer,
    create_job,
    pause_job,
    register_and_login,
    set_user_active,
)


# CV giả của một ứng viên làm backend.
FAKE_CV_TEXT = """NGUYEN VAN A
MUC TIEU NGHE NGHIEP
Lap trinh vien backend, xay dung API cho he thong noi bo.

KINH NGHIEM
Cong ty TNHH Phan mem XYZ - Thuc tap sinh lap trinh
06/2024 - 09/2024
Xay dung API bang Python va FastAPI, viet truy van SQL.

KY NANG
Python, FastAPI, SQL, Git
"""

BACKEND_JOB = {
    "title": "Lap trinh vien Python",
    "description": "Xay dung va bao tri API cho he thong noi bo.",
    "requirements": "Thanh thao Python, FastAPI. Biet SQL va Git.",
}

SALES_JOB = {
    "title": "Nhan vien kinh doanh bat dong san",
    "description": "Tim kiem khach hang va tu van du an can ho.",
    "requirements": "Giao tiep tot, chiu duoc ap luc doanh so.",
}


def upload_cv(client, headers: dict[str, str], content: bytes | None = None):
    if content is None:
        content = build_pdf_bytes(FAKE_CV_TEXT)

    return client.post(
        "/candidate/cv",
        files={"file": ("cv.pdf", content, "application/pdf")},
        headers=headers,
    )


# Dựng một nhà tuyển dụng đăng sẵn hai tin khác ngành nhau.
def create_two_jobs(client, email: str = "tuyendung@example.com"):
    employer_headers = create_employer(client, email)

    sales_job_id = create_job(client, employer_headers, **SALES_JOB)
    backend_job_id = create_job(client, employer_headers, **BACKEND_JOB)

    return employer_headers, backend_job_id, sales_job_id


def count_matches(session_factory) -> int:
    with session_factory() as database_session:
        return len(list(database_session.scalars(select(JobMatch))))


def read_recommendations(client, headers: dict[str, str], query: str = ""):
    return client.get(
        f"/candidate/job-recommendations{query}",
        headers=headers,
    )


def test_tai_cv_len_la_co_ngay_danh_sach_goi_y(client, session_factory):
    create_two_jobs(client)
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)

    # Điểm được chấm ngay trong lúc tải CV, không đợi ai bấm nút.
    assert count_matches(session_factory) == 2

    response = read_recommendations(client, headers)

    assert response.status_code == 200, response.text
    assert response.json()["total"] == 2


def test_tin_dung_nganh_dung_dau_danh_sach(client):
    _, backend_job_id, sales_job_id = create_two_jobs(client)
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)

    items = read_recommendations(client, headers).json()["items"]

    assert items[0]["job_id"] == backend_job_id
    assert items[0]["overall_score"] >= items[-1]["overall_score"]
    assert items[-1]["job_id"] == sales_job_id


def test_moi_goi_y_co_du_thong_tin_hien_thi(client):
    create_two_jobs(client)
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)

    item = read_recommendations(client, headers).json()["items"][0]

    assert item["title"] == BACKEND_JOB["title"]
    assert item["company_name"] == "Acme Co"
    assert "Python" in item["matched_skills"]
    assert item["model_name"]
    assert 0 <= item["overall_score"] <= 100


def test_gioi_han_so_luong_goi_y(client):
    create_two_jobs(client)
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)

    body = read_recommendations(client, headers, "?limit=1").json()

    # total là tổng số tin gợi ý, không phải số tin trong trang.
    assert body["total"] == 2
    assert len(body["items"]) == 1
    assert body["total_pages"] == 2


def test_phan_trang_goi_y_khong_trung_tin(client):
    create_two_jobs(client)
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)

    first = read_recommendations(client, headers, "?page=1&page_size=1").json()
    second = read_recommendations(client, headers, "?page=2&page_size=1").json()
    beyond = read_recommendations(client, headers, "?page=3&page_size=1").json()

    assert first["page"] == 1 and second["page"] == 2
    assert first["page_size"] == 1
    assert first["total"] == second["total"] == 2
    assert first["total_pages"] == 2
    assert first["items"][0]["job_id"] != second["items"][0]["job_id"]
    # Trang đầu có điểm cao hơn hoặc bằng trang sau.
    assert first["items"][0]["overall_score"] >= second["items"][0]["overall_score"]
    # Trang vượt quá số trang trả về rỗng nhưng vẫn giữ tổng.
    assert beyond["items"] == []
    assert beyond["total"] == 2


def test_mac_dinh_moi_trang_10_tin(client):
    create_two_jobs(client)
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)

    body = read_recommendations(client, headers).json()

    assert body["page"] == 1
    assert body["page_size"] == 10
    assert body["total_pages"] == 1
    assert len(body["items"]) == 2


def test_tham_so_phan_trang_sai_bi_tu_choi(client):
    create_two_jobs(client)
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)

    for query in ("?page=0", "?page_size=0", "?page_size=999"):
        assert read_recommendations(client, headers, query).status_code == 422


def test_lam_moi_goi_y_tra_ve_trang_duoc_chon(client):
    create_two_jobs(client)
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)

    response = client.post(
        "/candidate/job-recommendations?page=2&page_size=1",
        headers=headers,
    )

    assert response.status_code == 200, response.text
    assert response.json()["page"] == 2
    assert len(response.json()["items"]) == 1


def test_gioi_han_khong_hop_le_bi_tu_choi(client):
    create_two_jobs(client)
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)

    assert read_recommendations(client, headers, "?limit=0").status_code == 422
    assert read_recommendations(
        client,
        headers,
        "?limit=999",
    ).status_code == 422


def test_tin_dang_sau_khi_tai_cv_van_duoc_cham_bo_sung(client):
    employer_headers, _, _ = create_two_jobs(client)
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)

    new_job_id = create_job(
        client,
        employer_headers,
        title="Ky su du lieu",
        description="Xay dung pipeline du lieu bang Python.",
        requirements="Thanh thao Python va SQL.",
    )

    body = client.post(
        "/candidate/job-recommendations",
        headers=headers,
    ).json()

    assert new_job_id in [item["job_id"] for item in body["items"]]


def test_tin_tam_dung_khong_hien_trong_goi_y(client):
    employer_headers, backend_job_id, _ = create_two_jobs(client)
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)

    pause_job(client, employer_headers, backend_job_id)

    items = read_recommendations(client, headers).json()["items"]

    assert backend_job_id not in [item["job_id"] for item in items]


def test_tin_cua_doanh_nghiep_bi_khoa_khong_hien(client, session_factory):
    create_two_jobs(client)
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)

    admin_headers = create_admin(client, session_factory, "admin@example.com")
    set_user_active(client, admin_headers, "tuyendung@example.com", False)

    assert read_recommendations(client, headers).json()["total"] == 0


def test_chay_lai_goi_y_khong_tao_them_ban_ghi(client, session_factory):
    create_two_jobs(client)
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)

    response = client.post("/candidate/job-recommendations", headers=headers)

    assert response.status_code == 200, response.text
    assert count_matches(session_factory) == 2


def test_tai_cv_moi_thi_goi_y_duoc_cham_lai(client, session_factory):
    create_two_jobs(client)
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)

    first = read_recommendations(client, headers).json()["items"][0]

    upload_cv(
        client,
        headers,
        build_pdf_bytes("NGUYEN VAN B\nKY NANG\nJava, Spring Boot"),
    )

    second = read_recommendations(client, headers).json()["items"][0]

    assert count_matches(session_factory) == 2
    assert second["matched_skills"] != first["matched_skills"]


def test_chua_co_cv_thi_bao_404(client):
    create_two_jobs(client)
    headers = create_candidate(client, "ungvien@example.com")

    assert read_recommendations(client, headers).status_code == 404


def test_chua_co_ho_so_ung_vien_thi_bao_409(client):
    create_two_jobs(client)
    headers = register_and_login(client, "ungvien@example.com", "candidate")

    assert read_recommendations(client, headers).status_code == 409


def test_khong_co_tin_nao_thi_danh_sach_rong(client):
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)

    body = read_recommendations(client, headers).json()

    assert body["total"] == 0
    assert body["items"] == []


def test_nha_tuyen_dung_khong_xem_duoc_goi_y(client):
    employer_headers, _, _ = create_two_jobs(client)

    assert read_recommendations(client, employer_headers).status_code == 403


def test_khach_chua_dang_nhap_khong_xem_duoc(client):
    create_two_jobs(client)

    assert client.get("/candidate/job-recommendations").status_code == 401
