"""Tests for dataset validation, splitting, and feature transformation."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.preprocessing import (
    EXPECTED_COLUMNS,
    FEATURE_COLUMNS,
    DataValidationError,
    build_preprocessor,
    chronological_train_validation_test_split,
    remove_exact_duplicates,
    stratified_train_validation_test_split,
    validate_creditcard_dataset,
)


def make_frame(rows: int = 200) -> pd.DataFrame:
    """Create deterministic schema-valid data for unit tests only."""

    values: dict[str, np.ndarray] = {
        "Time": np.arange(rows, dtype=float),
        **{
            f"V{index}": np.linspace(-index, index, rows, dtype=float)
            for index in range(1, 29)
        },
        "Amount": np.linspace(1.0, 500.0, rows, dtype=float),
        "Class": np.tile([0, 0, 0, 1], rows // 4),
    }
    return pd.DataFrame(values, columns=EXPECTED_COLUMNS)


def test_validation_reports_quality_counts() -> None:
    frame = make_frame()
    frame = pd.concat([frame, frame.iloc[[0]]], ignore_index=True)

    report = validate_creditcard_dataset(frame)

    assert report.rows == 201
    assert report.columns == 31
    assert report.exact_duplicate_rows == 1
    assert report.fraudulent_transactions == 50


@pytest.mark.parametrize("invalid_value", [np.nan, np.inf, -np.inf])
def test_validation_rejects_missing_or_non_finite_features(
    invalid_value: float,
) -> None:
    frame = make_frame()
    frame.loc[0, "Amount"] = invalid_value

    with pytest.raises(DataValidationError):
        validate_creditcard_dataset(frame)


def test_validation_rejects_schema_mismatch() -> None:
    frame = make_frame().drop(columns="V28")

    with pytest.raises(DataValidationError, match="Missing"):
        validate_creditcard_dataset(frame)


def test_remove_exact_duplicates_does_not_modify_input() -> None:
    frame = make_frame()
    duplicated = pd.concat([frame, frame.iloc[[0, 1]]], ignore_index=True)

    result, removed = remove_exact_duplicates(duplicated)

    assert removed == 2
    assert len(result) == len(frame)
    assert len(duplicated) == len(frame) + 2


def test_stratified_split_is_reproducible_disjoint_and_stratified() -> None:
    frame = make_frame()

    first = stratified_train_validation_test_split(frame, random_state=42)
    second = stratified_train_validation_test_split(frame, random_state=42)

    assert first.sizes() == {"train": 140, "validation": 30, "test": 30}
    assert first.X_train.index.tolist() == second.X_train.index.tolist()
    assert first.y_train.mean() == pytest.approx(frame["Class"].mean(), abs=0.01)
    all_indices = (
        set(first.X_train.index)
        | set(first.X_validation.index)
        | set(first.X_test.index)
    )
    assert len(all_indices) == len(frame)


def test_chronological_split_has_strict_time_boundaries() -> None:
    frame = make_frame()
    splits = chronological_train_validation_test_split(frame)

    assert splits.X_train["Time"].max() < splits.X_validation["Time"].min()
    assert splits.X_validation["Time"].max() < splits.X_test["Time"].min()
    assert sum(splits.sizes().values()) == len(frame)


def test_preprocessor_is_fitted_on_training_data_only() -> None:
    frame = make_frame()
    train = frame.iloc[:100].loc[:, FEATURE_COLUMNS]
    validation = frame.iloc[100:150].loc[:, FEATURE_COLUMNS].copy()
    validation.loc[:, "Amount"] = 1_000_000.0
    preprocessor = build_preprocessor("standard")

    transformed_train = preprocessor.fit_transform(train)
    transformed_validation = preprocessor.transform(validation)
    learned_mean = preprocessor.named_transformers_["scale"].mean_

    assert transformed_train.columns.tolist() == list(FEATURE_COLUMNS)
    assert learned_mean[-1] == pytest.approx(train["Amount"].mean())
    assert transformed_validation["Amount"].mean() > 1_000


def test_preprocessor_rejects_unknown_scaler() -> None:
    with pytest.raises(ValueError, match="Unknown scaler"):
        build_preprocessor("not-a-scaler")
