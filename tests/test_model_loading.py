"""Model artifact loading and degraded-service behavior."""

from __future__ import annotations

import math
import shutil
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from api.main import create_app
from src.explainability import ShapExplainer
from src.models.artifacts import ArtifactIntegrityError, load_model_bundle
from src.preprocessing import FEATURE_COLUMNS
from tests.conftest import LEGITIMATE_TRANSACTION, make_settings


def test_artifacts_load_with_consistent_metadata() -> None:
    root = Path(__file__).resolve().parents[1]
    artifact_dir = root / "models" / "v1.0.0"
    if not (artifact_dir / "model.joblib").is_file():
        pytest.skip("Train the model artifacts before running artifact tests.")
    model, metadata, metrics = load_model_bundle(artifact_dir)

    assert hasattr(model, "predict_proba")
    assert metadata["model_version"] == "1.0.0"
    assert metadata["feature_count"] == 30
    assert metadata["probability_calibrated"] is False
    assert metrics["validation"]["support"]["fraud"] == 71
    assert metrics["test"]["support"]["fraud"] == 71

    # Lock the documented published metrics so an accidental artifact change is caught.
    assert metrics["validation"]["pr_auc"] == pytest.approx(0.8444, abs=5e-5)
    assert metrics["test"]["pr_auc"] == pytest.approx(0.7849, abs=5e-5)
    assert metrics["test"]["roc_auc"] == pytest.approx(0.9669, abs=5e-5)
    assert metrics["test"]["precision"] == pytest.approx(0.8462, abs=5e-5)
    assert metrics["test"]["recall"] == pytest.approx(0.7746, abs=5e-5)
    assert metrics["test"]["f1"] == pytest.approx(0.8088, abs=5e-5)
    assert metadata["prediction_threshold"] == pytest.approx(0.910613, abs=5e-7)
    assert metrics["test"]["confusion_matrix"] == {
        "true_negative": 42478,
        "false_positive": 10,
        "false_negative": 16,
        "true_positive": 55,
    }

    sample = pd.DataFrame(
        [
            {
                feature: LEGITIMATE_TRANSACTION[
                    "time" if feature == "Time" else "amount" if feature == "Amount" else feature.lower()
                ]
                for feature in FEATURE_COLUMNS
            }
        ]
    )
    explanation = ShapExplainer(model).explain_frame(sample)
    probability = float(explanation["probabilities"][0])
    margin = math.log(probability / (1 - probability))
    reconstructed = explanation["base_value"] + float(explanation["shap_values"].sum())
    assert reconstructed == pytest.approx(margin, abs=1e-4)


def test_tampered_artifact_is_rejected_before_deserialization(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[1]
    source = root / "models" / "v1.0.0"
    if not (source / "model.joblib").is_file():
        pytest.skip("Train the model artifacts before running artifact tests.")
    tampered = tmp_path / "v1.0.0"
    shutil.copytree(source, tampered)
    with (tampered / "model.joblib").open("ab") as stream:
        stream.write(b"tampered")

    with pytest.raises(ArtifactIntegrityError, match="integrity check failed"):
        load_model_bundle(tampered)


def test_database_initialization_failure_is_reported_without_crashing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail_migration(_engine: object) -> None:
        raise RuntimeError("migration failed")

    monkeypatch.setattr("api.main.init_database", fail_migration)
    app = create_app(make_settings(tmp_path))

    with TestClient(app) as client:
        health = client.get("/health")

    assert health.status_code == 503
    assert health.json()["status"] == "unhealthy"
    assert health.json()["database_connected"] is True
    assert health.json()["database_initialized"] is False
    assert "migration failed" not in health.text


def test_missing_artifacts_degrade_health_without_crashing(tmp_path: Path) -> None:
    settings = make_settings(tmp_path, model_dir=tmp_path / "missing-models")
    app = create_app(settings)

    with TestClient(app) as client:
        health = client.get("/health")
        prediction = client.post("/predict", json=LEGITIMATE_TRANSACTION)

    assert health.status_code == 200
    assert health.json()["status"] == "degraded"
    assert health.json()["model_loaded"] is False
    assert prediction.status_code == 503
    assert prediction.json()["error"]["code"] == "http_error"