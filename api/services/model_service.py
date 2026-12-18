"""Model inference, risk categorization, and SHAP explanation service."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from api.schemas.transactions import BatchPredictionRequest, TransactionInput
from src.explainability import ShapExplainer
from src.models.artifacts import load_model_bundle
from src.preprocessing.schema import FEATURE_COLUMNS

EXPLANATION_CAVEAT = (
    "SHAP values describe how the model combined these inputs for this prediction. "
    "They are not evidence of causation, and the score is not a calibrated real-world "
    "fraud probability."
)


def ensure_utc(value: datetime) -> datetime:
    """Return a timezone-aware UTC datetime."""

    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


class ModelService:
    """Load one immutable model bundle and score transactions without training."""

    def __init__(
        self,
        artifact_dir: str | Path,
        *,
        prediction_threshold: float | None = None,
        risk_medium_threshold: float | None = None,
        risk_high_threshold: float | None = None,
    ) -> None:
        self.artifact_dir = Path(artifact_dir)
        self.model, self.metadata, self.metrics = load_model_bundle(self.artifact_dir)
        config_path = self.artifact_dir / "training_config.json"
        self.training_config = (
            json.loads(config_path.read_text(encoding="utf-8")) if config_path.is_file() else {}
        )
        self.global_explanation = json.loads(
            (self.artifact_dir / "global_explanation.json").read_text(encoding="utf-8")
        )
        self.features: list[str] = list(self.metadata["features"])
        if self.features != list(FEATURE_COLUMNS):
            raise ValueError("Artifact feature list does not match the supported schema.")

        risk = self.metadata["risk_thresholds"]
        self.prediction_threshold = float(
            prediction_threshold
            if prediction_threshold is not None
            else self.metadata["prediction_threshold"]
        )
        self.medium_threshold = float(
            risk_medium_threshold if risk_medium_threshold is not None else risk["medium"]
        )
        self.high_threshold = float(
            risk_high_threshold if risk_high_threshold is not None else risk["high"]
        )
        if not (0.0 <= self.medium_threshold < self.high_threshold <= 1.0):
            raise ValueError("Risk thresholds must satisfy 0 <= medium < high <= 1.")
        if not (0.0 <= self.prediction_threshold <= 1.0):
            raise ValueError("Prediction threshold must lie in [0, 1].")

        self.explainer = ShapExplainer(self.model)

    def risk_category(self, probability: float) -> str:
        """Map an uncalibrated score to a configurable operational risk band."""

        if probability >= self.high_threshold:
            return "high"
        if probability >= self.medium_threshold:
            return "medium"
        return "low"

    def predict(self, request: BatchPredictionRequest) -> list[dict[str, Any]]:
        """Score transactions and build persistence-ready prediction payloads."""

        rows = [transaction.to_feature_row() for transaction in request.transactions]
        frame = pd.DataFrame(rows, columns=list(FEATURE_COLUMNS), dtype=float)
        explained = self.explainer.explain_transaction(frame)
        now = datetime.now(timezone.utc)
        payloads: list[dict[str, Any]] = []
        for transaction, row in zip(request.transactions, explained["rows"], strict=True):
            probability = float(row["probability"])
            contributions = row["contributions"]
            payloads.append(
                {
                    "transaction_timestamp": ensure_utc(transaction.transaction_timestamp or now),
                    "prediction": bool(probability >= self.prediction_threshold),
                    "fraud_probability": probability,
                    "risk_category": self.risk_category(probability),
                    "model_version": str(self.metadata["model_version"]),
                    "created_at": now,
                    "explanation_json": json.dumps(contributions, separators=(",", ":")),
                    "explanation_base_value": float(explained["base_value"]),
                    "explanation": contributions,
                }
            )
        return payloads

    def info(self) -> dict[str, Any]:
        """Return model identity, supported features, and thresholds."""

        return {
            "model_name": self.metadata["model_name"],
            "model_version": self.metadata["model_version"],
            "model_type": self.metadata["model_type"],
            "features": self.features,
            "feature_count": len(self.features),
            "prediction_threshold": self.prediction_threshold,
            "risk_thresholds": {
                "medium": self.medium_threshold,
                "high": self.high_threshold,
            },
            "probability_calibrated": bool(self.metadata["probability_calibrated"]),
            "probability_note": self.metadata["probability_note"],
            "global_explanation": self.global_explanation,
            "training_config": self.training_config,
        }

    def performance(self) -> dict[str, Any]:
        """Return genuine validation/test metrics bundled with the artifact."""

        return {
            "model_version": self.metadata["model_version"],
            "validation": self.metrics["validation"],
            "test": self.metrics["test"],
            "comparison": self.metrics.get("comparison", []),
            "evaluation_policy": self.metrics["evaluation_policy"],
        }