"""Kiểm thử trọng số điểm tổng (app/score_weights.py) và script học trọng số
(ml/learn_score_weights.py).

Không tải Sentence Transformers: hàm sinh vector được thay bằng hàm băm từ trong
tests/industry_fakes.py. Ma trận điểm dùng để thử script học là dữ liệu giả.
"""

import json

import numpy as np
import pytest

from app import config, matching, score_weights
from app.job_domains import DOMAIN_LABELS
from ml import learn_score_weights
from tests.industry_fakes import FAKE_MODEL_NAME, install_fake_encoder


CHUNKED_NAME = f"{FAKE_MODEL_NAME}#chunks-80x8"


def write_weights_file(path, semantic=0.3, **overrides):
    payload = {
        "format_version": score_weights.FORMAT_VERSION,
        "semantic_weight": semantic,
        "skill_weight": round(1 - semantic, 4),
        "embedding_model": CHUNKED_NAME,
    }
    payload.update(overrides)
    path.write_text(json.dumps(payload), encoding="utf-8")

    return path


@pytest.fixture()
def weights_file(tmp_path, monkeypatch):
    path = write_weights_file(tmp_path / "score_weights.json")
    monkeypatch.setattr(config, "SCORE_WEIGHTS_PATH", path)
    monkeypatch.setattr(config, "SCORE_WEIGHTS_ENABLED", True)
    score_weights.reset_cache()

    return path


# ---- Đọc trọng số ----


def test_default_weights_without_file():
    assert score_weights.get_weights() == (0.6, 0.4)


def test_learned_weights_are_used_with_matching_model(weights_file, monkeypatch):
    install_fake_encoder(monkeypatch)

    assert score_weights.get_weights() == (0.3, 0.7)


def test_learned_weights_ignored_for_other_embedding_model(weights_file, monkeypatch):
    install_fake_encoder(monkeypatch)
    write_weights_file(weights_file, embedding_model="other-model#chunks-80x8")
    score_weights.reset_cache()

    assert score_weights.get_weights() == (0.6, 0.4)


def test_learned_weights_ignored_without_embedding_model(weights_file):
    # Kiểm thử mặc định chạy bằng cách tính dự phòng TF-IDF.
    assert score_weights.get_weights() == (0.6, 0.4)


def test_disabled_flag_ignores_file(weights_file, monkeypatch):
    install_fake_encoder(monkeypatch)
    monkeypatch.setattr(config, "SCORE_WEIGHTS_ENABLED", False)
    score_weights.reset_cache()

    assert score_weights.get_weights() == (0.6, 0.4)


@pytest.mark.parametrize(
    "content",
    [
        "khong phai json",
        json.dumps({"format_version": 1}),
        json.dumps({"format_version": 99, "semantic_weight": 0.3, "skill_weight": 0.7}),
        json.dumps({"format_version": 1, "semantic_weight": 0.3, "skill_weight": 0.3}),
        json.dumps({"format_version": 1, "semantic_weight": 1.4, "skill_weight": -0.4}),
    ],
)
def test_invalid_file_falls_back_to_default(weights_file, monkeypatch, content):
    install_fake_encoder(monkeypatch)
    weights_file.write_text(content, encoding="utf-8")
    score_weights.reset_cache()

    assert score_weights.get_weights() == (0.6, 0.4)


# ---- Áp dụng vào điểm tổng ----


def test_combine_scores_uses_given_weights():
    assert matching.combine_scores(1.0, 0.0, True, (0.25, 0.75)) == pytest.approx(0.25)
    assert matching.combine_scores(0.5, 1.0, True) == pytest.approx(0.6 * 0.5 + 0.4 * 1.0)


def test_job_without_skills_ignores_weights():
    assert matching.combine_scores(0.8, 0.0, False, (0.1, 0.9)) == 0.8


JOB = {"title": "Lap trinh vien", "description": "API", "requirements": "Python, SQL"}


def test_learned_weights_apply_to_stored_vector_scores(weights_file, monkeypatch):
    install_fake_encoder(monkeypatch)

    [result] = matching.match_cv_with_jobs(
        "cv python",
        ["Python"],
        [JOB],
        semantic_values=[1.0],
        model_name=CHUNKED_NAME,
        job_skill_lists=[["Python", "SQL"]],
    )

    # 0,3 * 100 + 0,7 * 50
    assert result["overall_score"] == 65.0


def test_learned_weights_not_used_when_scores_computed_by_other_method(weights_file, monkeypatch):
    install_fake_encoder(monkeypatch)

    [result] = matching.match_cv_with_jobs(
        "cv python",
        ["Python"],
        [JOB],
        job_skill_lists=[["Python", "SQL"]],
    )
    expected = result["semantic_score"] * 0.6 + result["skill_score"] * 0.4

    assert result["overall_score"] == pytest.approx(expected, abs=0.1)


# ---- Script học trọng số ----


FINANCE_LABEL = sorted(DOMAIN_LABELS["finance"])[0]
TOURISM_LABEL = sorted(DOMAIN_LABELS["tourism"])[0]


def build_dataset(cv_per_label: int = 6, job_per_domain: int = 5):
    cvs = [
        {"id": f"cv-{index}", "label": label, "text": "", "group": "en"}
        for label in (FINANCE_LABEL, TOURISM_LABEL)
        for index in range(cv_per_label)
    ]
    # Đánh số lại để id không trùng giữa hai ngành.
    for number, cv in enumerate(cvs):
        cv["id"] = f"cv-{number}"

    jobs = [
        {"id": f"job-{number}", "label": domain, "text": ""}
        for number, domain in enumerate(
            ["finance"] * job_per_domain + ["tourism"] * job_per_domain
        )
    ]
    relevant = np.array([
        [job["label"] == ("finance" if cv["label"] == FINANCE_LABEL else "tourism") for job in jobs]
        for cv in cvs
    ])

    return cvs, jobs, relevant


def test_candidate_weights_cover_range():
    grid = learn_score_weights.candidate_weights()

    assert grid[0] == pytest.approx(learn_score_weights.MIN_WEIGHT)
    assert grid[-1] == pytest.approx(1 - learn_score_weights.MIN_WEIGHT)
    assert 0.6 in [round(value, 2) for value in grid]


def test_split_is_disjoint_complete_and_stable():
    cvs, _jobs, _relevant = build_dataset()

    learn, check = learn_score_weights.split_indexes(cvs)

    assert set(learn).isdisjoint(check)
    assert sorted(learn + check) == list(range(len(cvs)))
    assert learn_score_weights.split_indexes(cvs) == (learn, check)
    # Mỗi ngành có mặt ở cả hai nửa.
    for label in (FINANCE_LABEL, TOURISM_LABEL):
        assert any(cvs[i]["label"] == label for i in learn)
        assert any(cvs[i]["label"] == label for i in check)


def test_overall_for_weight_matches_formula():
    semantic = np.array([[80.0, 40.0]])
    skills = np.array([[0.5, 1.0]])
    has_skills = np.array([True, False])

    result = learn_score_weights.overall_for_weight(semantic, skills, has_skills, 0.25)

    assert result[0, 0] == pytest.approx(0.25 * 80 + 0.75 * 50)
    # Tin không nêu kỹ năng: lấy trọn điểm ngữ nghĩa.
    assert result[0, 1] == 40.0


def test_learns_low_semantic_weight_when_skills_are_informative():
    cvs, jobs, relevant = build_dataset()
    generator = np.random.default_rng(0)
    semantic = generator.uniform(0, 100, size=relevant.shape)
    skills = relevant.astype(float)
    has_skills = np.ones(len(jobs), dtype=bool)

    result = learn_score_weights.learn(semantic, skills, has_skills, cvs, jobs)

    assert result["learned_weight"] < 0.55
    assert result["use_learned"] is True
    assert result["semantic_weight"] == result["learned_weight"]
    assert result["check_learned"]["auc"] > result["check_default"]["auc"]


def test_keeps_default_when_learned_weight_is_not_clearly_better():
    cvs, jobs, relevant = build_dataset()
    generator = np.random.default_rng(1)
    # Điểm ngữ nghĩa đã tách hoàn toàn hai loại tin, kỹ năng chỉ là nhiễu rất nhỏ, tỉ lệ mặc định đã xếp đúng hết.
    semantic = np.where(relevant, 80.0, 20.0) + generator.uniform(0, 5, size=relevant.shape)
    skills = generator.uniform(0, 0.01, size=relevant.shape)
    has_skills = np.ones(len(jobs), dtype=bool)

    result = learn_score_weights.learn(semantic, skills, has_skills, cvs, jobs)

    assert result["use_learned"] is False
    assert result["semantic_weight"] == score_weights.DEFAULT_SEMANTIC_WEIGHT


def test_pick_best_breaks_ties_toward_default():
    rows = [
        {"semantic_weight": 0.2, "auc": 0.9, "mrr": 1.0},
        {"semantic_weight": 0.5, "auc": 0.9, "mrr": 1.0},
        {"semantic_weight": 0.8, "auc": 0.9, "mrr": 1.0},
    ]

    assert learn_score_weights.pick_best(rows)["semantic_weight"] == 0.5


def test_pick_best_prefers_higher_auc_then_mrr():
    rows = [
        {"semantic_weight": 0.6, "auc": 0.80, "mrr": 1.0},
        {"semantic_weight": 0.3, "auc": 0.85, "mrr": 0.5},
        {"semantic_weight": 0.2, "auc": 0.85, "mrr": 0.7},
    ]

    assert learn_score_weights.pick_best(rows)["semantic_weight"] == 0.2


def test_learn_needs_enough_cvs():
    cvs, jobs, relevant = build_dataset(cv_per_label=1)

    with pytest.raises(ValueError):
        learn_score_weights.learn(
            np.zeros(relevant.shape),
            np.zeros(relevant.shape),
            np.ones(len(jobs), dtype=bool),
            cvs,
            jobs,
        )


def test_written_file_is_read_back_by_app(tmp_path, monkeypatch):
    install_fake_encoder(monkeypatch)
    path = tmp_path / "models" / "score_weights.json"
    result = {
        "semantic_weight": 0.35,
        "learned_weight": 0.35,
        "use_learned": True,
        "check_learned": {"auc": 0.9},
        "check_default": {"auc": 0.8},
        "meta": {"embedding_model": CHUNKED_NAME, "created_at": "2026-01-01 00:00 UTC"},
    }

    learn_score_weights.write_weights(path, result)
    monkeypatch.setattr(config, "SCORE_WEIGHTS_PATH", path)
    monkeypatch.setattr(config, "SCORE_WEIGHTS_ENABLED", True)
    score_weights.reset_cache()

    assert score_weights.get_weights() == (0.35, 0.65)


def test_report_has_no_cv_content_and_mentions_decision():
    cvs, jobs, relevant = build_dataset()
    generator = np.random.default_rng(0)
    semantic = generator.uniform(0, 100, size=relevant.shape)
    result = learn_score_weights.learn(
        semantic,
        relevant.astype(float),
        np.ones(len(jobs), dtype=bool),
        cvs,
        jobs,
    )
    result["meta"] = {
        "created_at": "2026-01-01 00:00 UTC",
        "embedding_model": CHUNKED_NAME,
        "job_count": len(jobs),
        "cv_count": len(cvs),
        "learn_cv_count": result["learn_cv_count"],
        "check_cv_count": result["check_cv_count"],
    }

    report = learn_score_weights.build_report(result)

    assert "Kết luận" in report
    assert "Áp dụng" in report
    assert CHUNKED_NAME in report


def test_candidate_weights_can_be_capped():
    grid = learn_score_weights.candidate_weights(0.8)

    assert grid[-1] == pytest.approx(0.8)
    assert grid[0] == pytest.approx(learn_score_weights.MIN_WEIGHT)
    # Giới hạn cao hơn mức cho phép thì vẫn giữ mức cho phép.
    assert learn_score_weights.candidate_weights(0.99)[-1] == pytest.approx(0.9)

    with pytest.raises(ValueError):
        learn_score_weights.candidate_weights(0.05)


def test_learn_never_picks_weight_above_cap():
    cvs, jobs, relevant = build_dataset()
    generator = np.random.default_rng(1)
    # Ngữ nghĩa tách hẳn hai loại tin nên lưới không giới hạn sẽ chọn trọng số cao.
    semantic = np.where(relevant, 80.0, 20.0) + generator.uniform(0, 60, size=relevant.shape)
    skills = generator.uniform(0, 1, size=relevant.shape)
    has_skills = np.ones(len(jobs), dtype=bool)

    result = learn_score_weights.learn(semantic, skills, has_skills, cvs, jobs, max_semantic=0.7)

    assert result["max_semantic_weight"] == pytest.approx(0.7)
    assert result["learned_weight"] <= 0.7 + 1e-9
    assert max(row["semantic_weight"] for row in result["learn_rows"]) <= 0.7 + 1e-9
