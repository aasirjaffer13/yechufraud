"""Training-fold hyperparameter optimization helpers."""

from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.model_selection import RandomizedSearchCV, StratifiedKFold

from src.models.experiments import base_xgboost
from src.preprocessing.transformers import build_model_pipeline


def build_tuning_estimator(scale_pos_weight: float) -> Any:
    """Return the selected XGBoost family wrapped in its feature pipeline."""

    classifier = base_xgboost(scale_pos_weight=float(scale_pos_weight))
    return build_model_pipeline(classifier)


def tuning_parameter_distributions(scale_pos_weight: float) -> dict[str, list[Any]]:
    """Return a bounded randomized search space for XGBoost."""

    return {
        "classifier__n_estimators": [200, 300, 450],
        "classifier__max_depth": [3, 4, 5, 6],
        "classifier__learning_rate": [0.025, 0.04, 0.06, 0.09],
        "classifier__subsample": [0.75, 0.9, 1.0],
        "classifier__colsample_bytree": [0.65, 0.8, 1.0],
        "classifier__min_child_weight": [1, 3, 6],
        "classifier__gamma": [0.0, 0.3, 1.0],
        "classifier__reg_lambda": [0.5, 1.0, 3.0],
        "classifier__scale_pos_weight": [
            float(scale_pos_weight * 0.5),
            float(np.sqrt(scale_pos_weight)),
            float(scale_pos_weight),
            float(scale_pos_weight * 2.0),
        ],
    }


def run_randomized_search(
    X_train: Any,
    y_train: Any,
    *,
    scale_pos_weight: float,
    n_iter: int = 10,
    cv_folds: int = 5,
    random_state: int = 42,
    verbose: int = 2,
) -> RandomizedSearchCV:
    """Tune on training folds using average precision (PR-AUC)."""

    search = RandomizedSearchCV(
        estimator=build_tuning_estimator(scale_pos_weight),
        param_distributions=tuning_parameter_distributions(scale_pos_weight),
        n_iter=n_iter,
        scoring="average_precision",
        cv=StratifiedKFold(n_splits=cv_folds, shuffle=True, random_state=random_state),
        refit=True,
        random_state=random_state,
        n_jobs=1,
        verbose=verbose,
        error_score="raise",
    )
    search.fit(X_train, y_train)
    return search


def to_jsonable(value: Any) -> Any:
    """Recursively convert NumPy values for JSON serialization."""

    if isinstance(value, dict):
        return {str(key): to_jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [to_jsonable(item) for item in value]
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, np.ndarray):
        return value.tolist()
    return value