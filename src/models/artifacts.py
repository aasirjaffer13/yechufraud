"""Versioned serialization and loading of trained YechuFraud artifacts."""

from __future__ import annotations

import hashlib
import json
import platform
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import sklearn
import xgboost

from src.preprocessing.schema import FEATURE_COLUMNS


def file_sha256(path: str | Path) -> str:
    """Return the SHA-256 digest of a file."""

    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def runtime_versions() -> dict[str, str]:
    """Return versions relevant to artifact reproducibility."""

    return {
        "python": platform.python_version(),
        "numpy": np.__version__,
        "pandas": pd.__version__,
        "scikit_learn": sklearn.__version__,
        "xgboost": xgboost.__version__,
    }


def save_model_artifacts(
    *,
    output_dir: str | Path,
    model: Any,
    model_version: str,
    validation_metrics: dict[str, Any],
    test_metrics: dict[str, Any],
    config: dict[str, Any],
    global_explanation: dict[str, Any],
    comparison_metrics: list[dict[str, Any]] | None = None,
    extra_metadata: dict[str, Any] | None = None,
) -> Path:
    """Persist the model, preprocessor, metadata, metrics, and configuration.

    Training and preprocessing artifacts are written only by this offline path;
    API requests load them read-only.
    """

    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    model_path = directory / "model.joblib"
    preprocessor_path = directory / "preprocessor.joblib"
    joblib.dump(model, model_path)
    preprocessor = model.named_steps["preprocessor"] if hasattr(model, "named_steps") else None
    if preprocessor is None:
        raise ValueError("Final model must be a pipeline with a 'preprocessor' step.")
    joblib.dump(preprocessor, preprocessor_path)

    threshold = float(validation_metrics["threshold"])
    risk_thresholds = {
        "medium": float(threshold * 0.5),
        "high": threshold,
    }
    metadata = {
        "model_name": "YechuFraud XGBoost fraud classifier",
        "model_version": model_version,
        "model_type": "XGBClassifier",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "features": list(FEATURE_COLUMNS),
        "feature_count": len(FEATURE_COLUMNS),
        "target": "Class",
        "positive_class": 1,
        "prediction_threshold": threshold,
        "risk_thresholds": risk_thresholds,
        "probability_calibrated": False,
        "probability_note": (
            "Scores are model outputs, not validated real-world fraud probabilities. "
            "Calibration was measured but no post-hoc calibration was applied."
        ),
        "artifact_files": {
            "model": "model.joblib",
            "preprocessor": "preprocessor.joblib",
            "metrics": "metrics.json",
            "training_config": "training_config.json",
            "global_explanation": "global_explanation.json",
        },
        "artifact_hashes": {
            "model.joblib": file_sha256(model_path),
            "preprocessor.joblib": file_sha256(preprocessor_path),
        },
        "environment": runtime_versions(),
    }
    if extra_metadata:
        metadata.update(extra_metadata)

    _write_json(metadata, directory / "model_metadata.json")
    _write_json(
        {
            "model_version": model_version,
            "validation": validation_metrics,
            "test": test_metrics,
            "comparison": comparison_metrics or [],
            "evaluation_policy": (
                "Threshold and model were selected using training/validation only. "
                "The test partition was evaluated once after selection."
            ),
        },
        directory / "metrics.json",
    )
    _write_json(config, directory / "training_config.json")
    _write_json(global_explanation, directory / "global_explanation.json")
    _write_json({"features": list(FEATURE_COLUMNS)}, directory / "feature_metadata.json")
    return directory


class ArtifactIntegrityError(ValueError):
    """Raised when a serialized artifact does not match its recorded SHA-256."""


def load_model_bundle(
    artifact_dir: str | Path,
) -> tuple[Any, dict[str, Any], dict[str, Any]]:
    """Verify and load a versioned model pipeline, metadata, and metrics.

    Recorded SHA-256 digests are checked before joblib deserializes executable
    pickle data. Artifacts must still originate from a trusted training run.
    """

    directory = Path(artifact_dir)
    required = [
        directory / "model.joblib",
        directory / "model_metadata.json",
        directory / "metrics.json",
    ]
    missing = [str(path) for path in required if not path.is_file()]
    if missing:
        raise FileNotFoundError(f"Missing model artifact files: {missing}")

    metadata = json.loads((directory / "model_metadata.json").read_text(encoding="utf-8"))
    metrics = json.loads((directory / "metrics.json").read_text(encoding="utf-8"))
    recorded_hashes: dict[str, str] = metadata.get("artifact_hashes", {})
    if not recorded_hashes:
        raise ArtifactIntegrityError("Artifact metadata does not contain integrity hashes.")
    for filename, expected_hash in recorded_hashes.items():
        candidate = directory / filename
        if not candidate.is_file():
            raise ArtifactIntegrityError(f"Artifact listed in metadata is missing: {filename}")
        actual_hash = file_sha256(candidate)
        if actual_hash != expected_hash:
            raise ArtifactIntegrityError(
                f"SHA-256 integrity check failed for {filename}."
            )

    model = joblib.load(directory / "model.joblib")
    return model, metadata, metrics


def _write_json(payload: Any, path: Path) -> None:
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")