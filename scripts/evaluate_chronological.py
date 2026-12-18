"""Chronological holdout stress test using the selected model configuration."""

from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from sklearn.base import clone

from src.evaluation.metrics import (
    calibration_summary,
    evaluate_probabilities,
    optimize_f1_threshold,
    save_diagnostic_plots,
)
from src.models.artifacts import load_model_bundle
from src.preprocessing import (
    chronological_train_validation_test_split,
    load_creditcard_dataset,
    remove_exact_duplicates,
)
from src.preprocessing.transformers import build_model_pipeline


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    model, metadata, _ = load_model_bundle(root / "models" / "v1.0.0")
    raw = load_creditcard_dataset(root / "data" / "raw" / "creditcard.csv")
    deduplicated, removed = remove_exact_duplicates(raw)
    splits = chronological_train_validation_test_split(deduplicated)

    ratio = float((splits.y_train == 0).sum() / (splits.y_train == 1).sum())
    classifier = clone(model.named_steps["classifier"])
    classifier.set_params(scale_pos_weight=ratio)
    estimator = build_model_pipeline(classifier)
    estimator.fit(splits.X_train, splits.y_train)

    validation_probabilities = estimator.predict_proba(splits.X_validation)[:, 1]
    threshold = optimize_f1_threshold(splits.y_validation, validation_probabilities)
    validation_metrics = evaluate_probabilities(
        splits.y_validation, validation_probabilities, threshold
    )
    test_probabilities = estimator.predict_proba(splits.X_test)[:, 1]
    test_metrics = evaluate_probabilities(splits.y_test, test_probabilities, threshold)
    test_metrics["calibration"] = calibration_summary(splits.y_test, test_probabilities)

    save_diagnostic_plots(
        splits.y_test,
        test_probabilities,
        threshold,
        root / "reports" / "figures" / "chronological",
        title="chronological_holdout_test",
    )
    report = {
        "protocol": (
            "Fit the selected XGBoost configuration on the earliest 70% of rows, "
            "tune threshold on the next 15%, and evaluate the final 15%."
        ),
        "important_caveat": (
            "This is a separate temporal stress test, not the primary stratified "
            "experiment. Fraud prevalence and transaction behavior differ across "
            "time segments, and the dataset spans only about two days."
        ),
        "model_version": metadata["model_version"],
        "duplicates_removed_before_split": removed,
        "splits": {
            "train": {"rows": len(splits.X_train), "fraud": int(splits.y_train.sum())},
            "validation": {
                "rows": len(splits.X_validation),
                "fraud": int(splits.y_validation.sum()),
            },
            "test": {"rows": len(splits.X_test), "fraud": int(splits.y_test.sum())},
        },
        "time_boundaries": {
            "train_max": float(splits.X_train["Time"].max()),
            "validation_min": float(splits.X_validation["Time"].min()),
            "validation_max": float(splits.X_validation["Time"].max()),
            "test_min": float(splits.X_test["Time"].min()),
        },
        "scale_pos_weight_from_training_only": ratio,
        "validation": validation_metrics,
        "test": test_metrics,
    }
    destination = root / "reports" / "chronological_evaluation.json"
    destination.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"validation": validation_metrics, "test": test_metrics}, indent=2))


if __name__ == "__main__":
    main()