"""Training-only feature transformation factories."""

from __future__ import annotations

from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import RobustScaler, StandardScaler

from src.preprocessing.schema import FEATURE_COLUMNS


def build_preprocessor(scaler: str = "standard") -> ColumnTransformer:
    """Build an unfitted feature scaler in the canonical feature order.

    The returned transformer must be fitted only on a training partition or on
    training folds inside a model-selection pipeline.
    """

    scalers = {
        "standard": StandardScaler(),
        "robust": RobustScaler(),
    }
    try:
        selected_scaler = scalers[scaler]
    except KeyError as error:
        raise ValueError(
            f"Unknown scaler {scaler!r}; expected one of {sorted(scalers)}."
        ) from error

    return ColumnTransformer(
        transformers=[("scale", selected_scaler, list(FEATURE_COLUMNS))],
        remainder="drop",
        verbose_feature_names_out=False,
    ).set_output(transform="pandas")


def build_feature_selector() -> ColumnTransformer:
    """Select and order features without changing their values.

    Tree-based models do not require numeric scaling. Keeping an explicit
    pass-through preprocessor in their pipeline still enforces the training
    column order and makes the serialized artifact self-contained.
    """

    return ColumnTransformer(
        transformers=[("select", "passthrough", list(FEATURE_COLUMNS))],
        remainder="drop",
        verbose_feature_names_out=False,
    ).set_output(transform="pandas")


def build_model_pipeline(classifier: object) -> Pipeline:
    """Wrap an unscaled tree-based classifier in a feature-selection pipeline."""

    return Pipeline(
        [
            ("preprocessor", build_feature_selector()),
            ("classifier", classifier),
        ]
    )
