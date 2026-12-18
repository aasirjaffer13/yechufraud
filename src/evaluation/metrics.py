"""Classification metrics and diagnostic plots for imbalanced fraud detection."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    log_loss,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)


def predict_positive_scores(estimator: Any, features: Any) -> np.ndarray:
    """Return positive-class probabilities or an explicit unsupported error."""

    if not hasattr(estimator, "predict_proba"):
        raise TypeError(f"{type(estimator).__name__} does not expose predict_proba.")
    probabilities = np.asarray(estimator.predict_proba(features))
    if probabilities.ndim != 2 or probabilities.shape[1] != 2:
        raise ValueError("predict_proba must return one column per binary class.")
    return probabilities[:, 1]


def optimize_f1_threshold(
    y_true: np.ndarray | list[int], probabilities: np.ndarray | list[float]
) -> float:
    """Choose the validation threshold that maximizes F1.

    The threshold is selected only from validation predictions. Ties resolve to
    the highest threshold, which is more conservative.
    """

    labels = np.asarray(y_true, dtype=np.int8)
    scores = np.asarray(probabilities, dtype=np.float64)
    precision, recall, thresholds = precision_recall_curve(labels, scores)
    f1_values = np.divide(
        2 * precision[:-1] * recall[:-1],
        precision[:-1] + recall[:-1],
        out=np.zeros_like(precision[:-1]),
        where=(precision[:-1] + recall[:-1]) > 0,
    )
    if len(thresholds) == 0:
        return 0.5
    best_value = float(np.max(f1_values))
    best_indices = np.flatnonzero(np.isclose(f1_values, best_value))
    return float(thresholds[best_indices[-1]])


def evaluate_probabilities(
    y_true: np.ndarray | list[int],
    probabilities: np.ndarray | list[float],
    threshold: float,
) -> dict[str, Any]:
    """Compute discrimination, ranking, and threshold-specific metrics."""

    labels = np.asarray(y_true, dtype=np.int8)
    scores = np.asarray(probabilities, dtype=np.float64)
    predictions = (scores >= threshold).astype(np.int8)
    tn, fp, fn, tp = confusion_matrix(labels, predictions, labels=[0, 1]).ravel()
    false_positive_rate = fp / (fp + tn) if (fp + tn) else 0.0
    false_negative_rate = fn / (fn + tp) if (fn + tp) else 0.0

    return {
        "threshold": float(threshold),
        "accuracy": float(accuracy_score(labels, predictions)),
        "precision": float(precision_score(labels, predictions, zero_division=0)),
        "recall": float(recall_score(labels, predictions, zero_division=0)),
        "f1": float(f1_score(labels, predictions, zero_division=0)),
        "roc_auc": float(roc_auc_score(labels, scores)),
        "pr_auc": float(average_precision_score(labels, scores)),
        "balanced_accuracy": float(balanced_accuracy_score(labels, predictions)),
        "false_positive_rate": float(false_positive_rate),
        "false_negative_rate": float(false_negative_rate),
        "confusion_matrix": {
            "true_negative": int(tn),
            "false_positive": int(fp),
            "false_negative": int(fn),
            "true_positive": int(tp),
        },
        "support": {
            "legitimate": int((labels == 0).sum()),
            "fraud": int((labels == 1).sum()),
        },
    }


def threshold_curve(
    y_true: np.ndarray | list[int],
    probabilities: np.ndarray | list[float],
    points: int = 201,
) -> list[dict[str, float]]:
    """Return a compact precision/recall/F1 trade-off curve."""

    labels = np.asarray(y_true, dtype=np.int8)
    scores = np.asarray(probabilities, dtype=np.float64)
    thresholds = np.linspace(0.0, 1.0, points)
    curve = []
    for threshold in thresholds:
        predictions = (scores >= threshold).astype(np.int8)
        _, fp, fn, tp = confusion_matrix(labels, predictions, labels=[0, 1]).ravel()
        precision = tp / (tp + fp) if (tp + fp) else 0.0
        recall = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
        curve.append(
            {
                "threshold": float(threshold),
                "precision": float(precision),
                "recall": float(recall),
                "f1": float(f1),
            }
        )
    return curve


def save_diagnostic_plots(
    y_true: np.ndarray | list[int],
    probabilities: np.ndarray | list[float],
    threshold: float,
    destination: str | Path,
    *,
    title: str,
) -> list[str]:
    """Save ROC, precision-recall, and confusion-matrix figures."""

    labels = np.asarray(y_true, dtype=np.int8)
    scores = np.asarray(probabilities, dtype=np.float64)
    output_directory = Path(destination)
    output_directory.mkdir(parents=True, exist_ok=True)
    safe_name = "".join(
        character if character.isalnum() or character in "-_" else "_"
        for character in title
    ).lower()

    false_positive_rate, true_positive_rate, _ = roc_curve(labels, scores)
    roc_path = output_directory / f"{safe_name}_roc.png"
    plt.figure(figsize=(6, 5))
    plt.plot(false_positive_rate, true_positive_rate, color="#16866b", linewidth=2)
    plt.plot([0, 1], [0, 1], linestyle="--", color="#64748b", linewidth=1)
    plt.xlabel("False positive rate")
    plt.ylabel("True positive rate")
    plt.title(f"{title} — ROC")
    plt.tight_layout()
    plt.savefig(roc_path, dpi=150)
    plt.close()

    precision, recall, _ = precision_recall_curve(labels, scores)
    pr_path = output_directory / f"{safe_name}_precision_recall.png"
    plt.figure(figsize=(6, 5))
    plt.plot(recall, precision, color="#16866b", linewidth=2)
    plt.xlabel("Recall")
    plt.ylabel("Precision")
    plt.title(f"{title} — Precision-recall")
    plt.tight_layout()
    plt.savefig(pr_path, dpi=150)
    plt.close()

    metrics = evaluate_probabilities(labels, scores, threshold)
    counts = metrics["confusion_matrix"]
    matrix = np.array(
        [
            [counts["true_negative"], counts["false_positive"]],
            [counts["false_negative"], counts["true_positive"]],
        ]
    )
    confusion_path = output_directory / f"{safe_name}_confusion_matrix.png"
    figure, axis = plt.subplots(figsize=(5, 4))
    image = axis.imshow(matrix, cmap="Greens")
    for row in range(2):
        for column in range(2):
            axis.text(
                column,
                row,
                f"{matrix[row, column]:,}",
                ha="center",
                va="center",
                color="white" if matrix[row, column] > matrix.max() / 2 else "#0f172a",
            )
    axis.set(
        xticks=[0, 1],
        yticks=[0, 1],
        xticklabels=["Legitimate", "Fraud"],
        yticklabels=["Legitimate", "Fraud"],
        xlabel="Predicted",
        ylabel="Actual",
        title=f"{title} — Confusion matrix",
    )
    figure.colorbar(image, ax=axis, fraction=0.046, pad=0.04)
    figure.tight_layout()
    figure.savefig(confusion_path, dpi=150)
    plt.close(figure)

    return [str(roc_path), str(pr_path), str(confusion_path)]


def calibration_summary(
    y_true: np.ndarray | list[int],
    probabilities: np.ndarray | list[float],
    bins: int = 10,
) -> dict[str, Any]:
    """Measure probability calibration without modifying the model.

    A reliability table and expected calibration error describe how closely
    predicted scores match observed fraud frequencies. No post-hoc calibrator is
    fitted here.
    """

    labels = np.asarray(y_true, dtype=np.int8)
    scores = np.clip(np.asarray(probabilities, dtype=np.float64), 1e-15, 1 - 1e-15)
    binned = pd.qcut(pd.Series(scores).rank(method="first"), q=bins, duplicates="drop")
    table = (
        pd.DataFrame({"probability": scores, "observed": labels, "bin": binned})
        .groupby("bin", observed=True)
        .agg(
            count=("observed", "size"),
            mean_predicted_probability=("probability", "mean"),
            observed_fraud_rate=("observed", "mean"),
        )
        .reset_index(drop=True)
    )
    expected_calibration_error = float(
        (
            table["count"]
            / len(labels)
            * (
                table["mean_predicted_probability"]
                - table["observed_fraud_rate"]
            ).abs()
        ).sum()
    )
    return {
        "brier_score": float(brier_score_loss(labels, scores)),
        "log_loss": float(log_loss(labels, scores, labels=[0, 1])),
        "expected_calibration_error": expected_calibration_error,
        "reliability_table": table.to_dict(orient="records"),
        "interpretation": (
            "Scores are treated as uncalibrated unless this validation evidence "
            "supports otherwise. No post-hoc calibration was applied."
        ),
    }


def write_json(payload: Any, path: str | Path) -> None:
    """Write JSON with parent directories created as needed."""

    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(payload, indent=2), encoding="utf-8")