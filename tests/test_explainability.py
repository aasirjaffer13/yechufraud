"""SHAP explanation tests using a small deterministic pipeline."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.explainability import ShapExplainer, global_importance
from src.models.experiments import base_xgboost
from src.preprocessing import FEATURE_COLUMNS, build_model_pipeline


def fitted_small_model() -> tuple[object, pd.DataFrame]:
    rng = np.random.default_rng(42)
    features = pd.DataFrame(rng.normal(size=(120, 30)), columns=FEATURE_COLUMNS)
    labels = ((features["V17"] + features["V14"]) < -1.5).astype(int)
    model = build_model_pipeline(base_xgboost(n_estimators=12, n_jobs=2))
    model.fit(features, labels)
    return model, features.iloc[:5]


def test_shap_values_are_additive_with_log_odds_margin() -> None:
    model, sample = fitted_small_model()
    explanation = ShapExplainer(model).explain_frame(sample)

    probabilities = np.clip(explanation["probabilities"], 1e-12, 1 - 1e-12)
    margins = np.log(probabilities / (1 - probabilities))
    reconstructed = explanation["shap_values"].sum(axis=1) + explanation["base_value"]

    assert explanation["shap_values"].shape == (5, 30)
    assert np.allclose(reconstructed, margins, atol=1e-4)


def test_local_explanation_is_ranked_by_absolute_contribution() -> None:
    model, sample = fitted_small_model()
    row = ShapExplainer(model).explain_transaction(sample.iloc[[0]])["rows"][0]
    magnitudes = [abs(item["contribution"]) for item in row["contributions"]]

    assert len(row["contributions"]) == 30
    assert magnitudes == sorted(magnitudes, reverse=True)
    assert all(
        item["direction"]
        == ("increases_risk" if item["contribution"] >= 0 else "decreases_risk")
        for item in row["contributions"]
    )


def test_global_importance_returns_every_feature() -> None:
    model, sample = fitted_small_model()
    result = ShapExplainer(model).explain_frame(sample)
    importance = global_importance(result["shap_values"])

    assert len(importance["mean_absolute_shap"]) == 30
    assert len(importance["mean_signed_shap"]) == 30
    assert all(value >= 0 for value in importance["mean_absolute_shap"].values())
    assert "not establish causality" in importance["caveat"]


def test_explainer_rejects_missing_feature() -> None:
    model, sample = fitted_small_model()
    explainer = ShapExplainer(model)
    with pytest.raises(ValueError, match="Missing required features"):
        explainer.explain_frame(sample.drop(columns="V28"))