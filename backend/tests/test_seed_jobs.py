"""Kiểm thử script nạp tin tuyển dụng mẫu (seed_jobs.py).

Dùng database SQLite trong bộ nhớ của conftest.py và file VietJobs giả trong
thư mục tạm.
"""

import csv

from sqlalchemy import func, select

import seed_jobs
from app.models import EmployerProfile, Job, JobClassification, JobEmbedding, User


CATEGORIES = {
    "công_nghệ_thông_tin_kỹ_thuật_số": "Lập trình viên",
    "tài_chính_kế_toán_ngân_hàng_bảo_hiểm": "Kế toán",
    "logistics_vận_tải_chuỗi_cung_ứng": "Nhân viên kho",
}


def write_vietjobs(path, per_category=10):
    columns = ["job_title", "description", "requirements_text", "category", "location", "contract_type"]

    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()

        for category, title in CATEGORIES.items():
            for index in range(per_category):
                writer.writerow({
                    "job_title": f"{title} {index}",
                    "description": " ".join(f"mota{index}{word}" for word in range(30)),
                    "requirements_text": "Có kinh nghiệm",
                    "category": category,
                    "location": "Quận 1, TP. Hồ Chí Minh",
                    "contract_type": "Toàn thời gian",
                })

    return path


def count(session_factory, model) -> int:
    with session_factory() as database_session:
        return database_session.scalar(select(func.count()).select_from(model))


def test_map_location_and_employment_type():
    assert seed_jobs.map_location("Quận 1, TP. Hồ Chí Minh") == "TP. Hồ Chí Minh"
    assert seed_jobs.map_location("ha noi") == "Hà Nội"
    assert seed_jobs.map_location("Sao Hỏa") is None
    assert seed_jobs.map_location(None) is None
    assert seed_jobs.map_employment_type("Bán thời gian") == "Bán thời gian"
    assert seed_jobs.map_employment_type("Full-time") == "Toàn thời gian"
    assert seed_jobs.map_employment_type("Thời vụ") is None


def test_employer_email():
    assert seed_jobs.employer_email("hr_legal") == "ntd-mau-hr-legal@example.com"


def test_pick_rows_uses_only_the_test_split(tmp_path):
    path = write_vietjobs(tmp_path / "vietjobs.csv")
    rows = seed_jobs.read_vietjobs_with_extra_columns(path)

    picked = seed_jobs.pick_rows(rows, per_domain=2)
    records, _stats = seed_jobs.build_records(rows)
    train, _test = seed_jobs.dataset.split_records(seed_jobs.cap_per_domain(records, 1500))
    train_titles = {rows[int(record["id"].split("-")[1]) - 1]["job_title"] for record in train}

    assert len(picked) == 6
    assert {domain for domain, _row in picked} == {"it", "finance", "logistics"}
    assert not any(row["job_title"] in train_titles for _domain, row in picked)
    assert picked == seed_jobs.pick_rows(rows, per_domain=2)


def test_main_seeds_jobs_without_duplicates(tmp_path, session_factory, capsys):
    path = write_vietjobs(tmp_path / "vietjobs.csv")

    assert seed_jobs.main(["--file", str(path), "--per-domain", "2"], session_factory) == 0
    assert seed_jobs.main(["--file", str(path), "--per-domain", "2"], session_factory) == 0

    assert count(session_factory, Job) == 6
    assert count(session_factory, EmployerProfile) == 3

    with session_factory() as database_session:
        job = database_session.scalars(select(Job)).first()
        user = database_session.scalar(select(User).where(User.email == "ntd-mau-it@example.com"))

    assert job.location == "TP. Hồ Chí Minh"
    assert job.employment_type == "Toàn thời gian"
    assert job.is_active is True
    assert user.role == "employer"
    assert "bỏ qua 6 tin" in capsys.readouterr().out


def test_seeded_employer_can_log_in(tmp_path, session_factory, client):
    path = write_vietjobs(tmp_path / "vietjobs.csv")
    seed_jobs.main(["--file", str(path), "--per-domain", "1"], session_factory)

    response = client.post(
        "/auth/login",
        json={"email": "ntd-mau-it@example.com", "password": seed_jobs.DEFAULT_PASSWORD},
    )

    assert response.status_code == 200, response.text


def test_remove_deletes_sample_accounts_and_jobs(tmp_path, session_factory):
    path = write_vietjobs(tmp_path / "vietjobs.csv")
    seed_jobs.main(["--file", str(path), "--per-domain", "2"], session_factory)

    with session_factory() as database_session:
        job_id = database_session.scalars(select(Job.id)).first()
        database_session.add(JobClassification(job_id=job_id, label="it", confidence=0.9, top_labels=[]))
        database_session.add(JobEmbedding(job_id=job_id, vector=b"\x00" * 8, model_name="mo-hinh"))
        database_session.commit()

    assert seed_jobs.main(["--remove"], session_factory) == 0

    assert count(session_factory, Job) == 0
    assert count(session_factory, EmployerProfile) == 0
    assert count(session_factory, JobClassification) == 0
    assert count(session_factory, JobEmbedding) == 0
    assert count(session_factory, User) == 0


def test_remove_keeps_real_accounts(tmp_path, session_factory, client):
    from tests.helpers import create_employer, create_job

    headers = create_employer(client, "that@example.com")
    create_job(client, headers)

    assert seed_jobs.main(["--remove"], session_factory) == 0
    assert count(session_factory, Job) == 1


def test_main_stops_without_data(tmp_path, session_factory, monkeypatch, capsys):
    monkeypatch.setattr(seed_jobs, "VIETJOBS_DIR", tmp_path / "khong-co")

    assert seed_jobs.main([], session_factory) == 1
    assert "Chưa có file CSV" in capsys.readouterr().out
