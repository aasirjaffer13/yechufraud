"""SHAP-based explanation helpers for YechuFraud prediction pipelines."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
import shap

from src.preprocessing.schema import FEATURE_COLUMNS


class ShapExplainer:
    """Compute local SHAP contributions for a fitted scikit-learn/XGBoost pipeline.

    Contributions are in log-odds (margin) units for the fraud class. They
    describe model behavior and are not evidence of causal effects.
    """

    def __init__(self, model_pipeline: Any) -> None:
        if not hasattr(model_pipeline, "named_steps"):
            raise TypeError("SHAP explanations require a fitted pipeline.")
        if "classifier" not in model_pipeline.named_steps:
            raise ValueError("Pipeline must expose a 'classifier' step.")
        if "preprocessor" not in model_pipeline.named_steps:
            raise ValueError("Pipeline must expose a 'preprocessor' step.")
        self._pipeline = model_pipeline
        self._preprocessor = model_pipeline.named_steps["preprocessor"]
        self._classifier = model_pipeline.named_steps["classifier"]
        if type(self._classifier).__name__ != "XGBClassifier":
            raise TypeError(
                "This explainability implementation supports the selected XGBoost pipeline."
            )
        self._explainer = shap.TreeExplainer(self._classifier)

    def explain_frame(self, raw_features: pd.DataFrame) -> dict[str, Any]:
        """Return probabilities, base value, and per-feature SHAP contributions."""

        missing = [feature for feature in FEATURE_COLUMNS if feature not in raw_features.columns]
        if missing:
            raise ValueError(f"Missing required features: {missing}")
        selected = raw_features.loc[:, FEATURE_COLUMNS]
        transformed = self._preprocessor.transform(selected)
        probabilities = self._classifier.predict_proba(transformed)[:, 1]
        shap_values = np.asarray(self._explainer.shap_values(transformed), dtype=float)
        if shap_values.ndim == 3:
            shap_values = shap_values[:, :, 1]
        if shap_values.shape != (len(selected), len(FEATURE_COLUMNS)):
            raise ValueError(f"Unexpected SHAP shape: {shap_values.shape}")
        base_values = np.asarray(self._explainer.expected_value, dtype=float).reshape(-1)
        base_value = float(base_values[-1] if base_values.size > 1 else base_values[0])
        return {
            "probabilities": probabilities,
            "shap_values": shap_values,
            "base_value": base_value,
            "features": list(FEATURE_COLUMNS),
            "units": "log-odds contribution toward the fraud class",
        }

    def explain_transaction(self, raw_features: pd.DataFrame) -> dict[str, Any]:
        """Explain one or more transactions with ranked feature contributions.

        Raw feature values are not included in the returned payload.
        """

        explanation = self.explain_frame(raw_features)
        rows = []
        for row_index in range(len(raw_features)):
            contributions = explanation["shap_values"][row_index]
            order = np.argsort(np.abs(contributions))[::-1]
            rows.append(
                {
                    "probability": float(explanation["probabilities"][row_index]),
                    "base_value_log_odds": explanation["base_value"],
                    "contributions": [
                        {
                            "feature": FEATURE_COLUMNS[index],
                            "contribution": float(contributions[index]),
                            "direction": "increases_risk" if contributions[index] >= 0 else "decreases_risk",
                        }
                        for index in order
                    ],
                }
            )
        return {"rows": rows, "units": explanation["units"], "base_value": explanation["base_value"]}


def global_importance(shap_values: np.ndarray) -> dict[str, Any]:
    """Summarize global mean absolute SHAP importance."""

    values = np.asarray(shap_values, dtype=float)
    mean_abs = np.mean(np.abs(values), axis=0)
    mean_signed = np.mean(values, axis=0)
    order = np.argsort(mean_abs)[::-1]
    return {
        "features": list(FEATURE_COLUMNS),
        "mean_absolute_shap": {
            FEATURE_COLUMNS[index]: float(mean_abs[index]) for index in order
        },
        "mean_signed_shap": {
            FEATURE_COLUMNS[index]: float(mean_signed[index]) for index in order
        },
        "units": "log-odds",
        "caveat": (
            "Global SHAP importance summarizes model behavior on the explanation "
            "sample. It does not establish causality or guarantee out-of-sample stability."
        ),
    }