"""Kiểm thử quy tắc chọn ngành theo xác suất cộng dồn (app/industry_filter.py) và
script đo hai tham số của nó (ml/evaluate_cumulative_filter.py).

Xác suất là dữ liệu giả, không cần mô hình hay dữ liệu thật.
"""

import numpy as np
import pytest

from app.industry_filter import pick_labels
from app.industry_labels import INDUSTRY_LABELS, expand_to_groups
from ml import evaluate_cumulative_filter as evaluation


CLASSES = sorted(INDUSTRY_LABELS)
EDUCATION = "EDUCATION"
FOOD = "FOOD-AND-BEVERAGES"
AGRICULTURE = "AGRICULTURE"
AVIATION = "AVIATION"
OTHERS = [label for label in CLASSES if label not in {EDUCATION, FOOD, AGRICULTURE, AVIATION}]


def top(*pairs):
    return [{"label": label, "confidence": value} for label, value in pairs]


# Một hàng xác suất theo thứ tự CLASSES, phần còn lại chia đều cho các ngành khác.
def row(**named):
    values = {label: 0.0 for label in CLASSES}
    values.update({label.replace("_", "-"): value for label, value in named.items()})
    rest = 1.0 - sum(values.values())
    free = [label for label in CLASSES if values[label] == 0.0]

    for label in free:
        values[label] = rest / len(free)

    return np.array([values[label] for label in CLASSES])


# ---- pick_labels ----


def test_confident_cv_takes_top_count_only():
    labels = top((EDUCATION, 0.6), (FOOD, 0.3), (AGRICULTURE, 0.1))

    assert pick_labels(labels, True, 2, 0.8, 5) == [EDUCATION, FOOD]


def test_unsure_cv_takes_labels_until_cumulative_reached():
    labels = top((EDUCATION, 0.4), (FOOD, 0.3), (AGRICULTURE, 0.2), (AVIATION, 0.1))

    assert pick_labels(labels, False, 2, 0.8, 5) == [EDUCATION, FOOD, AGRICULTURE]


def test_exact_cumulative_value_is_enough():
    labels = top((EDUCATION, 0.5), (FOOD, 0.3), (AGRICULTURE, 0.2))

    assert pick_labels(labels, False, 2, 0.8, 5) == [EDUCATION, FOOD]


def test_unsure_cv_not_filtered_when_max_labels_not_enough():
    labels = top((EDUCATION, 0.3), (FOOD, 0.3), (AGRICULTURE, 0.2), (AVIATION, 0.2))

    assert pick_labels(labels, False, 2, 0.8, 2) is None


def test_not_filtered_when_saved_labels_do_not_reach_target():
    labels = top((EDUCATION, 0.3), (FOOD, 0.2))

    assert pick_labels(labels, False, 2, 0.8, 5) is None
    assert pick_labels([], False, 2, 0.8, 5) is None


# ---- Mô phỏng từng CV ----


def test_simulation_filtered_cv_keeps_true_label_in_selected_groups():
    probabilities = row(EDUCATION=0.35, FOOD_AND_BEVERAGES=0.3, AGRICULTURE=0.2, AVIATION=0.1)

    filtered, kept_true, kept_share = evaluation.simulate_cv(
        probabilities, CLASSES, FOOD, 0.8, 5, 2
    )

    assert filtered is True
    assert kept_true is True
    assert kept_share == len(expand_to_groups({EDUCATION, FOOD, AGRICULTURE})) / len(CLASSES)  # 0,35 + 0,3 + 0,2 đã đủ 0,8


def test_simulation_marks_dropped_true_label():
    probabilities = row(EDUCATION=0.45, FOOD_AND_BEVERAGES=0.4)

    filtered, kept_true, _share = evaluation.simulate_cv(
        probabilities, CLASSES, AVIATION, 0.8, 5, 2
    )

    assert filtered is True
    assert kept_true is False


def test_simulation_not_filtered_counts_as_kept():
    probabilities = row(EDUCATION=0.2, FOOD_AND_BEVERAGES=0.2)

    filtered, kept_true, kept_share = evaluation.simulate_cv(
        probabilities, CLASSES, AVIATION, 0.99, 3, 2
    )

    assert (filtered, kept_true, kept_share) == (False, True, 1.0)


# ---- Chỉ số theo cặp tham số ----


def build_matrix():
    # Ba CV chưa rõ ngành (độ tin cậy dưới 0,5) và một CV rõ ngành bị bỏ qua.
    return np.array([
        row(EDUCATION=0.4, FOOD_AND_BEVERAGES=0.35, AGRICULTURE=0.1),
        row(EDUCATION=0.4, FOOD_AND_BEVERAGES=0.35, AGRICULTURE=0.1),
        row(EDUCATION=0.3, FOOD_AND_BEVERAGES=0.2),
        row(EDUCATION=0.9),
    ])


def test_only_unsure_cvs_are_measured():
    result = evaluation.evaluate_setting(
        build_matrix(), CLASSES, [EDUCATION, AVIATION, EDUCATION, EDUCATION], 0.7, 5, 0.5, 2
    )

    assert result["cv_count"] == 3


def test_metrics_for_a_setting():
    # CV 1: lọc, giữ đúng. CV 2: lọc (0,75 + 0,1 đủ 0,8 nhưng ngành AVIATION bị loại). CV 3: không lọc.
    result = evaluation.evaluate_setting(
        build_matrix(), CLASSES, [FOOD, AVIATION, EDUCATION, EDUCATION], 0.8, 5, 0.5, 2
    )

    assert result["filtered_share"] == pytest.approx(2 / 3)
    assert result["retained_when_filtered"] == pytest.approx(1 / 2)
    assert result["retained_overall"] == pytest.approx(2 / 3)
    assert 0 < result["kept_share"] < 1


def test_no_unsure_cv_gives_none():
    matrix = np.array([row(EDUCATION=0.9)])

    assert evaluation.evaluate_setting(matrix, CLASSES, [EDUCATION], 0.8, 5, 0.5, 2) is None
    assert evaluation.evaluate_group(matrix, CLASSES, [EDUCATION], 0.5, 2, 0.95) is None


def test_stricter_target_never_filters_more_cvs():
    matrix = build_matrix()
    labels = [FOOD, AVIATION, EDUCATION, EDUCATION]
    loose = evaluation.evaluate_setting(matrix, CLASSES, labels, 0.6, 5, 0.5, 2)
    strict = evaluation.evaluate_setting(matrix, CLASSES, labels, 0.9, 5, 0.5, 2)

    assert strict["filtered_share"] <= loose["filtered_share"]


# ---- Đề xuất ----


def make_row(prob, labels, retained, kept):
    return {
        "cumulative_prob": prob,
        "max_labels": labels,
        "retained_overall": retained,
        "kept_share": kept,
    }


def test_recommend_picks_strongest_filter_meeting_target():
    rows = [
        make_row(0.6, 3, 0.90, 0.20),
        make_row(0.8, 5, 0.96, 0.40),
        make_row(0.9, 5, 0.99, 0.70),
    ]

    assert evaluation.recommend(rows, 0.95) is rows[1]


def test_recommend_breaks_ties_toward_smaller_values():
    rows = [make_row(0.9, 5, 0.97, 0.4), make_row(0.8, 5, 0.97, 0.4), make_row(0.8, 4, 0.97, 0.4)]

    assert evaluation.recommend(rows, 0.95) is rows[2]


def test_recommend_falls_back_to_best_retention_when_target_unreachable():
    rows = [make_row(0.6, 3, 0.80, 0.2), make_row(0.9, 5, 0.90, 0.6)]

    assert evaluation.recommend(rows, 0.95) is rows[1]


def test_group_evaluation_and_report_have_no_cv_content():
    matrix = build_matrix()
    group = evaluation.evaluate_group(matrix, CLASSES, [FOOD, AVIATION, EDUCATION, EDUCATION], 0.5, 2, 0.5)
    meta = {
        "created_at": "2026-01-01 00:00 UTC",
        "model_name": "fake-model",
        "min_confidence": 0.5,
        "top_count": 2,
        "min_retained": 0.5,
    }

    report = evaluation.build_report(meta, {evaluation.GROUP_EN: group})

    assert len(group["rows"]) == len(evaluation.PROBABILITY_GRID) * len(evaluation.MAX_LABELS_GRID)
    assert "Đề xuất" in report
    assert "(đề xuất)" in report
    assert "Luôn lọc bằng 2 ngành đầu" in report
