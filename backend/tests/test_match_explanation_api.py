"""Kiểm thử API lời giải thích cho điểm phù hợp, dùng LLM giả.

CV và tin tuyển dụng đều là dữ liệu giả tạo trong test, không dùng CV thật.
"""

from sqlalchemy import select

from app.models import JobMatch
from tests.helpers import (
    build_pdf_bytes,
    create_candidate,
    create_employer,
    create_job,
    register_and_login,
)
from tests.llm_fakes import FAKE_EXPLANATION, install_fake_llm


FAKE_CV_TEXT = """NGUYEN VAN A
Email: nguyenvana@example.com - Dien thoai: 0912 345 678

MUC TIEU NGHE NGHIEP
Lap trinh vien backend, mong muon xay dung he thong API.

KINH NGHIEM
Cong ty TNHH Phan mem XYZ - Thuc tap sinh lap trinh
06/2024 - 09/2024
Xay dung API bang Python va FastAPI.

KY NANG
Python, FastAPI, SQL, Git
"""

CANDIDATE_EMAIL = "nguyenvana@example.com"


def setup_candidate_with_job(client):
    employer_headers = create_employer(client, "tuyendung@example.com")
    job_id = create_job(
        client,
        employer_headers,
        title="Lap trinh vien Python",
        description="Xay dung API cho he thong noi bo.",
        requirements="Thanh thao Python, FastAPI. Biet SQL va Docker.",
    )

    headers = create_candidate(client, CANDIDATE_EMAIL, "Nguyen Van A")
    response = client.post(
        "/candidate/cv",
        files={
            "file": ("cv.pdf", build_pdf_bytes(FAKE_CV_TEXT), "application/pdf")
        },
        headers=headers,
    )
    assert response.status_code == 201, response.text

    return employer_headers, headers, job_id


def explanation_url(job_id: int) -> str:
    return f"/candidate/jobs/{job_id}/match/explanation"


def saved_explanation(session_factory, job_id: int) -> str | None:
    with session_factory() as database_session:
        match = database_session.scalar(
            select(JobMatch).where(JobMatch.job_id == job_id)
        )

        return match.explanation if match else None


def test_chua_cau_hinh_llm_van_tra_200_va_bao_chua_bat(client):
    _, headers, job_id = setup_candidate_with_job(client)

    response = client.get(explanation_url(job_id), headers=headers)

    assert response.status_code == 200, response.text
    data = response.json()
    assert data["status"] == "unavailable"
    assert data["explanation"] is None
    assert data["message"]


def test_sinh_loi_giai_thich_va_luu_vao_job_matches(
    client,
    session_factory,
    monkeypatch,
):
    fake = install_fake_llm(monkeypatch)
    _, headers, job_id = setup_candidate_with_job(client)

    response = client.get(explanation_url(job_id), headers=headers)

    assert response.status_code == 200, response.text
    data = response.json()
    assert data["status"] == "ready"
    assert data["explanation"] == FAKE_EXPLANATION
    assert len(fake.calls) == 1
    assert saved_explanation(session_factory, job_id) == FAKE_EXPLANATION

    match_response = client.get(
        f"/candidate/jobs/{job_id}/match",
        headers=headers,
    )
    assert match_response.json()["explanation"] == FAKE_EXPLANATION


def test_lan_mo_sau_doc_ban_da_luu_khong_goi_llm_nua(client, monkeypatch):
    fake = install_fake_llm(monkeypatch)
    _, headers, job_id = setup_candidate_with_job(client)

    client.get(explanation_url(job_id), headers=headers)
    response = client.get(explanation_url(job_id), headers=headers)

    assert response.json()["status"] == "ready"
    assert len(fake.calls) == 1


def test_tao_lai_thi_goi_llm_va_ghi_de(client, session_factory, monkeypatch):
    fake = install_fake_llm(monkeypatch)
    _, headers, job_id = setup_candidate_with_job(client)
    client.get(explanation_url(job_id), headers=headers)

    fake.reply = "Lời giải thích mới cho ứng viên, đủ dài để được giữ lại."
    response = client.post(explanation_url(job_id), headers=headers)

    assert response.json()["explanation"] == fake.reply
    assert len(fake.calls) == 2
    assert saved_explanation(session_factory, job_id) == fake.reply


def test_khong_gui_ho_ten_email_so_dien_thoai_cho_llm(client, monkeypatch):
    fake = install_fake_llm(monkeypatch)
    _, headers, job_id = setup_candidate_with_job(client)

    client.get(explanation_url(job_id), headers=headers)

    prompt = fake.last_prompt_text()
    assert "NGUYEN VAN A" not in prompt.upper()
    assert "@" not in prompt
    assert "0912" not in prompt
    assert "XYZ" not in prompt
    assert "Lap trinh vien Python" in prompt
    assert "Docker" in prompt


def test_llm_loi_thi_bao_failed_diem_van_xem_duoc(
    client,
    session_factory,
    monkeypatch,
):
    fake = install_fake_llm(monkeypatch, reply="   ")
    _, headers, job_id = setup_candidate_with_job(client)

    response = client.get(explanation_url(job_id), headers=headers)

    assert response.status_code == 200
    assert response.json()["status"] == "failed"
    assert saved_explanation(session_factory, job_id) is None

    match_response = client.get(
        f"/candidate/jobs/{job_id}/match",
        headers=headers,
    )
    assert match_response.status_code == 200
    assert match_response.json()["overall_score"] >= 0


def test_loi_bat_ngo_trong_luc_goi_llm_khong_lam_hong_api(client, monkeypatch):
    fake = install_fake_llm(monkeypatch)
    fake.error = RuntimeError("loi bat ngo")
    _, headers, job_id = setup_candidate_with_job(client)

    response = client.get(explanation_url(job_id), headers=headers)

    assert response.status_code == 200
    assert response.json()["status"] == "failed"


def test_loi_khi_tao_lai_van_giu_loi_giai_thich_cu(client, monkeypatch):
    fake = install_fake_llm(monkeypatch)
    _, headers, job_id = setup_candidate_with_job(client)
    client.get(explanation_url(job_id), headers=headers)

    fake.reply = ""
    response = client.post(explanation_url(job_id), headers=headers)

    data = response.json()
    assert data["status"] == "failed"
    assert data["explanation"] == FAKE_EXPLANATION


def test_chua_cham_diem_thi_cham_truoc_roi_moi_giai_thich(
    client,
    session_factory,
    monkeypatch,
):
    install_fake_llm(monkeypatch)
    _, headers, job_id = setup_candidate_with_job(client)

    with session_factory() as database_session:
        for match in database_session.scalars(select(JobMatch)):
            database_session.delete(match)
        database_session.commit()

    response = client.get(explanation_url(job_id), headers=headers)

    assert response.json()["status"] == "ready"
    assert saved_explanation(session_factory, job_id) == FAKE_EXPLANATION


def test_cham_lai_ma_diem_doi_thi_xoa_loi_giai_thich_cu(
    client,
    session_factory,
    monkeypatch,
):
    install_fake_llm(monkeypatch)
    employer_headers, headers, job_id = setup_candidate_with_job(client)
    client.get(explanation_url(job_id), headers=headers)

    response = client.put(
        f"/employer/jobs/{job_id}",
        json={
            "title": "Ke toan tong hop",
            "description": "Lap bao cao tai chinh hang thang.",
            "requirements": "Thanh thao Excel, ke toan thue.",
            "location": None,
            "employment_type": None,
            "is_active": True,
        },
        headers=employer_headers,
    )
    assert response.status_code == 200, response.text

    client.post(f"/candidate/jobs/{job_id}/match", headers=headers)

    assert saved_explanation(session_factory, job_id) is None


def test_cham_lai_ma_diem_khong_doi_thi_giu_loi_giai_thich(
    client,
    session_factory,
    monkeypatch,
):
    install_fake_llm(monkeypatch)
    _, headers, job_id = setup_candidate_with_job(client)
    client.get(explanation_url(job_id), headers=headers)

    client.post(f"/candidate/jobs/{job_id}/match", headers=headers)

    assert saved_explanation(session_factory, job_id) == FAKE_EXPLANATION


def test_chi_ung_vien_duoc_xem_loi_giai_thich(client):
    _, _, job_id = setup_candidate_with_job(client)
    employer_headers = register_and_login(
        client,
        "tuyendung2@example.com",
        "employer",
    )

    response = client.get(explanation_url(job_id), headers=employer_headers)

    assert response.status_code == 403


def test_tin_khong_ton_tai_tra_404(client):
    _, headers, _ = setup_candidate_with_job(client)

    response = client.get(explanation_url(9999), headers=headers)

    assert response.status_code == 404
