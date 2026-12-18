"""Unit tests for imbalanced classification metrics and calibration helpers."""

from __future__ import annotations

import pytest

from src.evaluation.metrics import (
    calibration_summary,
    evaluate_probabilities,
    optimize_f1_threshold,
    threshold_curve,
)


def test_metrics_at_perfect_separation() -> None:
    metrics = evaluate_probabilities(
        y_true=[0, 0, 1, 1],
        probabilities=[0.1, 0.2, 0.8, 0.9],
        threshold=0.5,
    )

    assert metrics["precision"] == 1.0
    assert metrics["recall"] == 1.0
    assert metrics["f1"] == 1.0
    assert metrics["roc_auc"] == 1.0
    assert metrics["pr_auc"] == 1.0
    assert metrics["confusion_matrix"] == {
        "true_negative": 2,
        "false_positive": 0,
        "false_negative": 0,
        "true_positive": 2,
    }


def test_metrics_expose_false_positive_and_false_negative_rates() -> None:
    metrics = evaluate_probabilities(
        y_true=[0, 0, 0, 1, 1],
        probabilities=[0.9, 0.1, 0.1, 0.8, 0.2],
        threshold=0.5,
    )

    assert metrics["confusion_matrix"]["false_positive"] == 1
    assert metrics["confusion_matrix"]["false_negative"] == 1
    assert metrics["false_positive_rate"] == pytest.approx(1 / 3)
    assert metrics["false_negative_rate"] == pytest.approx(1 / 2)


def test_f1_threshold_optimization_and_curve() -> None:
    threshold = optimize_f1_threshold([0, 0, 0, 1, 1], [0.1, 0.2, 0.4, 0.8, 0.9])

    assert threshold == pytest.approx(0.8)
    curve = threshold_curve([0, 0, 1, 1], [0.1, 0.2, 0.8, 0.9], points=11)
    assert len(curve) == 11
    assert curve[0]["threshold"] == 0.0
    assert curve[-1]["threshold"] == 1.0
    assert all(0.0 <= point["f1"] <= 1.0 for point in curve)


def test_calibration_summary_is_bounded() -> None:
    result = calibration_summary(
        y_true=[0, 0, 0, 1, 1, 1],
        probabilities=[0.05, 0.1, 0.2, 0.7, 0.8, 0.95],
        bins=3,
    )

    assert 0.0 <= result["brier_score"] <= 1.0
    assert result["log_loss"] >= 0.0
    assert 0.0 <= result["expected_calibration_error"] <= 1.0
    assert sum(row["count"] for row in result["reliability_table"]) == 6
    assert "No post-hoc calibration" in result["interpretation"]