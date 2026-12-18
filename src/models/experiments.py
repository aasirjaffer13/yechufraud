"""Reproducible baseline and imbalanced-learning experiments."""

from __future__ import annotations

from dataclasses import dataclass
from time import perf_counter
from typing import Any

import numpy as np
from imblearn.over_sampling import SMOTE
from imblearn.pipeline import Pipeline as ImbalancedPipeline
from imblearn.under_sampling import RandomUnderSampler
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import QuantileTransformer
from xgboost import XGBClassifier

from src.evaluation.metrics import evaluate_probabilities, optimize_f1_threshold
from src.preprocessing.transformers import build_preprocessor

RANDOM_STATE = 42


@dataclass
class ExperimentResult:
    """Container for one fitted experiment and validation performance."""

    name: str
    configuration: dict[str, Any]
    estimator: Any
    probabilities: np.ndarray
    threshold: float
    metrics: dict[str, Any]
    training_seconds: float

    def summary_row(self) -> dict[str, Any]:
        """Flatten validation metrics for a comparison table."""

        return {
            "experiment": self.name,
            **{
                key: self.metrics[key]
                for key in (
                    "threshold",
                    "accuracy",
                    "precision",
                    "recall",
                    "f1",
                    "roc_auc",
                    "pr_auc",
                    "false_positive_rate",
                    "false_negative_rate",
                )
            },
            "training_seconds": self.training_seconds,
            "configuration": self.configuration,
        }


def base_xgboost(**overrides: Any) -> XGBClassifier:
    """Create the common XGBoost baseline configuration."""

    parameters = {
        "n_estimators": 300,
        "max_depth": 4,
        "learning_rate": 0.05,
        "subsample": 0.8,
        "colsample_bytree": 0.8,
        "min_child_weight": 1,
        "reg_lambda": 1.0,
        "objective": "binary:logistic",
        "eval_metric": "aucpr",
        "tree_method": "hist",
        "device": "cpu",
        "n_jobs": -1,
        "random_state": RANDOM_STATE,
    }
    parameters.update(overrides)
    return XGBClassifier(**parameters)


def build_baseline_estimators() -> dict[str, tuple[Any, dict[str, Any]]]:
    """Return unfitted supervised baselines with documented configurations."""

    return {
        "logistic_regression": (
            Pipeline(
                [
                    ("preprocessor", build_preprocessor("standard")),
                    (
                        "classifier",
                        LogisticRegression(
                            max_iter=2_000,
                            solver="lbfgs",
                            random_state=RANDOM_STATE,
                        ),
                    ),
                ]
            ),
            {"family": "linear", "scaling": "standard", "class_weight": None},
        ),
        "random_forest": (
            Pipeline(
                [
                    (
                        "classifier",
                        RandomForestClassifier(
                            n_estimators=300,
                            max_depth=None,
                            min_samples_leaf=2,
                            max_features="sqrt",
                            n_jobs=-1,
                            random_state=RANDOM_STATE,
                        ),
                    )
                ]
            ),
            {"family": "bagged trees", "scaling": "none", "class_weight": None},
        ),
        "xgboost": (
            Pipeline([("classifier", base_xgboost())]),
            {"family": "boosted trees", "scaling": "none", "class_weight": None},
        ),
    }


def fit_supervised_experiment(
    name: str,
    estimator: Any,
    configuration: dict[str, Any],
    X_train: Any,
    y_train: Any,
    X_validation: Any,
    y_validation: Any,
) -> ExperimentResult:
    """Fit one supervised experiment and select its validation F1 threshold."""

    start = perf_counter()
    estimator.fit(X_train, y_train)
    training_seconds = perf_counter() - start
    probabilities = np.asarray(estimator.predict_proba(X_validation))[:, 1]
    threshold = optimize_f1_threshold(y_validation, probabilities)
    metrics = evaluate_probabilities(y_validation, probabilities, threshold)
    return ExperimentResult(
        name=name,
        configuration=configuration,
        estimator=estimator,
        probabilities=probabilities,
        threshold=threshold,
        metrics=metrics,
        training_seconds=training_seconds,
    )


def fit_isolation_forest(
    X_train: Any,
    y_train: Any,
    X_validation: Any,
    y_validation: Any,
) -> ExperimentResult:
    """Fit unsupervised anomaly detection and map anomaly scores to [0, 1].

    Labels are used only for validation metric calculation and threshold choice;
    they are never passed to IsolationForest.
    """

    del y_train
    estimator = Pipeline(
        [
            (
                "classifier",
                IsolationForest(
                    n_estimators=300,
                    contamination="auto",
                    max_samples="auto",
                    n_jobs=-1,
                    random_state=RANDOM_STATE,
                ),
            ),
            (
                "normalizer",
                QuantileTransformer(
                    n_quantiles=1_000,
                    output_distribution="uniform",
                    random_state=RANDOM_STATE,
                ),
            ),
        ]
    )
    start = perf_counter()
    train_anomaly_scores = (
        -estimator.named_steps["classifier"]
        .fit(X_train)
        .decision_function(X_train)
        .reshape(-1, 1)
    )
    estimator.named_steps["normalizer"].fit(train_anomaly_scores)
    validation_anomaly_scores = (
        -estimator.named_steps["classifier"]
        .decision_function(X_validation)
        .reshape(-1, 1)
    )
    probabilities = (
        estimator.named_steps["normalizer"].transform(validation_anomaly_scores).ravel()
    )
    training_seconds = perf_counter() - start
    threshold = optimize_f1_threshold(y_validation, probabilities)
    metrics = evaluate_probabilities(y_validation, probabilities, threshold)
    return ExperimentResult(
        name="isolation_forest",
        configuration={
            "family": "unsupervised anomaly detection",
            "labels_used_in_training": False,
            "contamination": "auto",
            "score_mapping": "quantile-transformed negative decision function",
        },
        estimator=estimator,
        probabilities=probabilities,
        threshold=threshold,
        metrics=metrics,
        training_seconds=training_seconds,
    )


def build_imbalance_experiments(
    y_train: Any | None = None,
) -> dict[str, tuple[Any, dict[str, Any]]]:
    """Construct training-only sampling and class-weight alternatives.

    ``scale_pos_weight`` is derived from the training labels only. Labels are
    never used to design the resampling transformations beyond their class ratio.
    """

    if y_train is None:
        scale_pos_weight = 1.0
    else:
        labels = np.asarray(y_train, dtype=np.int8)
        positive_count = int(labels.sum())
        negative_count = int(len(labels) - positive_count)
        scale_pos_weight = negative_count / max(positive_count, 1)

    return {
        "xgboost_scale_pos_weight": (
            Pipeline(
                [
                    (
                        "classifier",
                        base_xgboost(scale_pos_weight=scale_pos_weight),
                    )
                ]
            ),
            {
                "sampling": "none",
                "class_weighting": "scale_pos_weight",
                "scale_pos_weight": scale_pos_weight,
            },
        ),
        "xgboost_random_undersampling": (
            ImbalancedPipeline(
                [
                    (
                        "sampler",
                        RandomUnderSampler(
                            sampling_strategy=0.10, random_state=RANDOM_STATE
                        ),
                    ),
                    ("classifier", base_xgboost()),
                ]
            ),
            {
                "sampling": "random undersampling",
                "sampling_strategy": 0.10,
                "scope": "training only",
            },
        ),
        "xgboost_smote": (
            ImbalancedPipeline(
                [
                    (
                        "sampler",
                        SMOTE(
                            sampling_strategy=0.10,
                            k_neighbors=5,
                            random_state=RANDOM_STATE,
                        ),
                    ),
                    ("classifier", base_xgboost()),
                ]
            ),
            {
                "sampling": "SMOTE",
                "sampling_strategy": 0.10,
                "scope": "training only",
            },
        ),
        "xgboost_smote_undersampling": (
            ImbalancedPipeline(
                [
                    (
                        "smote",
                        SMOTE(
                            sampling_strategy=0.10,
                            k_neighbors=5,
                            random_state=RANDOM_STATE,
                        ),
                    ),
                    (
                        "undersampler",
                        RandomUnderSampler(
                            sampling_strategy=1.0, random_state=RANDOM_STATE
                        ),
                    ),
                    ("classifier", base_xgboost()),
                ]
            ),
            {
                "sampling": "SMOTE followed by random undersampling",
                "smote_strategy": 0.10,
                "final_ratio": 1.0,
                "scope": "training only",
            },
        ),
    }