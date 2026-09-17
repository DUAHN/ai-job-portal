"""Kiểm thử API xem và chạy lại điểm phù hợp giữa CV và tin tuyển dụng.

Mọi CV và tin tuyển dụng ở đây đều là dữ liệu giả tạo trong test,
không dùng CV thật và không chứa dữ liệu cá nhân của ai.
"""

from sqlalchemy import select

from app.models import JobMatch
from tests.helpers import (
    build_pdf_bytes,
    build_pdf_without_text_bytes,
    create_admin,
    create_candidate,
    create_employer,
    create_job,
    pause_job,
    register_and_login,
    set_user_active,
)


# Nội dung CV giả của một ứng viên làm backend.
FAKE_CV_TEXT = """NGUYEN VAN A
MUC TIEU NGHE NGHIEP
Lap trinh vien backend, mong muon xay dung he thong API.

HOC VAN
Truong Dai hoc Cong nghe ABC, Cu nhan Cong nghe thong tin
2021 - 2025

KINH NGHIEM
Cong ty TNHH Phan mem XYZ - Thuc tap sinh lap trinh
06/2024 - 09/2024
Xay dung API bang Python va FastAPI.

KY NANG
Python, FastAPI, SQL, Git
"""


def upload_cv(client, headers: dict[str, str], content: bytes | None = None):
    if content is None:
        content = build_pdf_bytes(FAKE_CV_TEXT)

    return client.post(
        "/candidate/cv",
        files={"file": ("cv.pdf", content, "application/pdf")},
        headers=headers,
    )


# Dựng sẵn một nhà tuyển dụng có tin phù hợp với CV giả ở trên.
def create_matching_job(client, email: str = "tuyendung@example.com"):
    employer_headers = create_employer(client, email)
    job_id = create_job(
        client,
        employer_headers,
        title="Lap trinh vien Python",
        description="Xay dung API cho he thong noi bo.",
        requirements="Thanh thao Python, FastAPI. Biet SQL va Docker.",
    )

    return employer_headers, job_id


def count_matches(session_factory) -> int:
    with session_factory() as database_session:
        return len(list(database_session.scalars(select(JobMatch))))


def test_xem_diem_phu_hop_tra_ve_du_cac_truong(client):
    _, job_id = create_matching_job(client)
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)

    response = client.get(f"/candidate/jobs/{job_id}/match", headers=headers)

    assert response.status_code == 200, response.text

    body = response.json()

    assert body["job_id"] == job_id
    assert 0 <= body["semantic_score"] <= 100
    assert 0 <= body["skill_score"] <= 100
    assert 0 <= body["overall_score"] <= 100
    assert body["model_name"]
    assert body["explanation"] is None


def test_ky_nang_khop_va_con_thieu_duoc_liet_ke(client):
    _, job_id = create_matching_job(client)
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)

    body = client.get(
        f"/candidate/jobs/{job_id}/match",
        headers=headers,
    ).json()

    assert "Python" in body["matched_skills"]
    assert "FastAPI" in body["matched_skills"]
    assert "Docker" in body["missing_skills"]


def test_ket_qua_duoc_luu_lai_va_dung_lai_lan_sau(client, session_factory):
    _, job_id = create_matching_job(client)
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)

    first = client.get(
        f"/candidate/jobs/{job_id}/match",
        headers=headers,
    ).json()
    second = client.get(
        f"/candidate/jobs/{job_id}/match",
        headers=headers,
    ).json()

    assert count_matches(session_factory) == 1
    assert first["id"] == second["id"]
    assert first["created_at"] == second["created_at"]


def test_chay_lai_so_khop_khong_tao_them_ban_ghi(client, session_factory):
    _, job_id = create_matching_job(client)
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)

    first = client.get(
        f"/candidate/jobs/{job_id}/match",
        headers=headers,
    ).json()

    response = client.post(
        f"/candidate/jobs/{job_id}/match",
        headers=headers,
    )

    assert response.status_code == 200, response.text
    assert count_matches(session_factory) == 1
    assert response.json()["id"] == first["id"]


def test_chua_co_cv_thi_bao_404(client):
    _, job_id = create_matching_job(client)
    headers = create_candidate(client, "ungvien@example.com")

    response = client.get(f"/candidate/jobs/{job_id}/match", headers=headers)

    assert response.status_code == 404


def test_chua_co_ho_so_ung_vien_thi_bao_409(client):
    _, job_id = create_matching_job(client)
    headers = register_and_login(client, "ungvien@example.com", "candidate")

    response = client.get(f"/candidate/jobs/{job_id}/match", headers=headers)

    assert response.status_code == 409


def test_tin_khong_ton_tai_thi_bao_404(client):
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)

    response = client.get("/candidate/jobs/9999/match", headers=headers)

    assert response.status_code == 404


def test_tin_da_tam_dung_thi_bao_404(client):
    employer_headers, job_id = create_matching_job(client)
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)

    pause_job(client, employer_headers, job_id)

    response = client.get(f"/candidate/jobs/{job_id}/match", headers=headers)

    assert response.status_code == 404


def test_tin_cua_doanh_nghiep_bi_khoa_thi_bao_404(client, session_factory):
    _, job_id = create_matching_job(client)
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)

    admin_headers = create_admin(client, session_factory, "admin@example.com")
    set_user_active(client, admin_headers, "tuyendung@example.com", False)

    response = client.get(f"/candidate/jobs/{job_id}/match", headers=headers)

    assert response.status_code == 404


def test_cv_khong_co_chu_van_tra_ve_ket_qua(client):
    _, job_id = create_matching_job(client)
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers, build_pdf_without_text_bytes())

    response = client.get(f"/candidate/jobs/{job_id}/match", headers=headers)

    assert response.status_code == 200, response.text

    body = response.json()

    assert body["overall_score"] == 0
    assert body["matched_skills"] == []
    assert body["missing_skills"]


def test_nha_tuyen_dung_khong_duoc_xem_diem_phu_hop(client):
    employer_headers, job_id = create_matching_job(client)

    response = client.get(
        f"/candidate/jobs/{job_id}/match",
        headers=employer_headers,
    )

    assert response.status_code == 403


def test_khach_chua_dang_nhap_khong_xem_duoc(client):
    _, job_id = create_matching_job(client)

    assert client.get(f"/candidate/jobs/{job_id}/match").status_code == 401


def test_moi_ung_vien_chi_thay_ket_qua_cua_cv_minh(client):
    _, job_id = create_matching_job(client)

    first_headers = create_candidate(client, "ungvien1@example.com")
    upload_cv(client, first_headers)
    first = client.get(
        f"/candidate/jobs/{job_id}/match",
        headers=first_headers,
    ).json()

    second_headers = create_candidate(client, "ungvien2@example.com")
    upload_cv(
        client,
        second_headers,
        build_pdf_bytes("NGUYEN VAN B\nKY NANG\nJava, Spring Boot"),
    )
    second = client.get(
        f"/candidate/jobs/{job_id}/match",
        headers=second_headers,
    ).json()

    assert first["cv_id"] != second["cv_id"]
    assert first["id"] != second["id"]


def test_tai_cv_moi_thi_ket_qua_duoc_cham_lai(client, session_factory):
    _, job_id = create_matching_job(client)
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)

    first = client.get(
        f"/candidate/jobs/{job_id}/match",
        headers=headers,
    ).json()

    # CV mới có kỹ năng khác hẳn nên kết quả cũ phải bị thay, không cộng dồn.
    upload_cv(
        client,
        headers,
        build_pdf_bytes("NGUYEN VAN B\nKY NANG\nJava, Spring Boot"),
    )

    second = client.get(
        f"/candidate/jobs/{job_id}/match",
        headers=headers,
    ).json()

    assert count_matches(session_factory) == 1
    assert second["matched_skills"] != first["matched_skills"]
    assert second["created_at"] != first["created_at"]


def test_xoa_cv_thi_xoa_ket_qua_so_khop(client, session_factory):
    _, job_id = create_matching_job(client)
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)

    client.get(f"/candidate/jobs/{job_id}/match", headers=headers)
    client.delete("/candidate/cv", headers=headers)

    assert count_matches(session_factory) == 0


def test_trich_xuat_lai_thi_xoa_ket_qua_so_khop(client, session_factory):
    _, job_id = create_matching_job(client)
    headers = create_candidate(client, "ungvien@example.com")
    upload_cv(client, headers)

    client.get(f"/candidate/jobs/{job_id}/match", headers=headers)
    client.post("/candidate/cv/extraction", headers=headers)

    assert count_matches(session_factory) == 0
