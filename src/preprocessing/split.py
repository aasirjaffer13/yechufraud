"""Leakage-aware dataset splitting utilities."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from src.preprocessing.schema import FEATURE_COLUMNS, TARGET_COLUMN


@dataclass(frozen=True)
class DatasetSplits:
    """Train, validation, and untouched test partitions."""

    X_train: pd.DataFrame
    X_validation: pd.DataFrame
    X_test: pd.DataFrame
    y_train: pd.Series
    y_validation: pd.Series
    y_test: pd.Series

    def sizes(self) -> dict[str, int]:
        """Return row counts for each partition."""

        return {
            "train": len(self.X_train),
            "validation": len(self.X_validation),
            "test": len(self.X_test),
        }


def remove_exact_duplicates(frame: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Remove exact duplicate rows before splitting.

    Removing duplicates before splitting prevents identical rows from crossing
    partition boundaries. The caller should retain and report the removed count.
    """

    duplicate_count = int(frame.duplicated().sum())
    deduplicated = frame.drop_duplicates().reset_index(drop=True)
    return deduplicated, duplicate_count


def stratified_train_validation_test_split(
    frame: pd.DataFrame,
    *,
    train_size: float = 0.70,
    validation_size: float = 0.15,
    test_size: float = 0.15,
    random_state: int = 42,
) -> DatasetSplits:
    """Create reproducible stratified train, validation, and test partitions."""

    _validate_split_sizes(train_size, validation_size, test_size)
    X = frame.loc[:, FEATURE_COLUMNS]
    y = frame[TARGET_COLUMN].astype(np.int8)

    holdout_size = validation_size + test_size
    X_train, X_holdout, y_train, y_holdout = train_test_split(
        X,
        y,
        train_size=train_size,
        test_size=holdout_size,
        stratify=y,
        random_state=random_state,
    )
    relative_test_size = test_size / holdout_size
    X_validation, X_test, y_validation, y_test = train_test_split(
        X_holdout,
        y_holdout,
        test_size=relative_test_size,
        stratify=y_holdout,
        random_state=random_state,
    )

    splits = DatasetSplits(
        X_train=X_train.copy(),
        X_validation=X_validation.copy(),
        X_test=X_test.copy(),
        y_train=y_train.copy(),
        y_validation=y_validation.copy(),
        y_test=y_test.copy(),
    )
    _assert_disjoint_indices(splits)
    return splits


def chronological_train_validation_test_split(
    frame: pd.DataFrame,
    *,
    train_size: float = 0.70,
    validation_size: float = 0.15,
    test_size: float = 0.15,
) -> DatasetSplits:
    """Split by elapsed time without dividing equal timestamps across partitions.

    Resulting proportions can differ slightly from requested values because all
    rows sharing a boundary timestamp remain in the later partition.
    """

    _validate_split_sizes(train_size, validation_size, test_size)
    ordered = frame.sort_values("Time", kind="stable")
    times = ordered["Time"].to_numpy()
    train_position = int(len(ordered) * train_size)
    validation_position = int(len(ordered) * (train_size + validation_size))
    train_boundary = times[train_position]
    validation_boundary = times[validation_position]
    train_end = int(np.searchsorted(times, train_boundary, side="left"))
    validation_end = int(np.searchsorted(times, validation_boundary, side="left"))

    if train_end == 0 or validation_end <= train_end or validation_end >= len(ordered):
        raise ValueError("Unable to create non-empty chronological partitions.")

    partitions = (
        ordered.iloc[:train_end],
        ordered.iloc[train_end:validation_end],
        ordered.iloc[validation_end:],
    )
    splits = DatasetSplits(
        X_train=partitions[0].loc[:, FEATURE_COLUMNS].copy(),
        X_validation=partitions[1].loc[:, FEATURE_COLUMNS].copy(),
        X_test=partitions[2].loc[:, FEATURE_COLUMNS].copy(),
        y_train=partitions[0][TARGET_COLUMN].astype(np.int8).copy(),
        y_validation=partitions[1][TARGET_COLUMN].astype(np.int8).copy(),
        y_test=partitions[2][TARGET_COLUMN].astype(np.int8).copy(),
    )
    _assert_disjoint_indices(splits)
    if not (
        splits.X_train["Time"].max() < splits.X_validation["Time"].min()
        and splits.X_validation["Time"].max() < splits.X_test["Time"].min()
    ):
        raise AssertionError("Chronological partitions overlap in elapsed time.")
    return splits


def _validate_split_sizes(
    train_size: float, validation_size: float, test_size: float
) -> None:
    sizes = (train_size, validation_size, test_size)
    if any(size <= 0 or size >= 1 for size in sizes):
        raise ValueError("Every split size must be between 0 and 1.")
    if not np.isclose(sum(sizes), 1.0):
        raise ValueError("Train, validation, and test sizes must sum to 1.0.")


def _assert_disjoint_indices(splits: DatasetSplits) -> None:
    train_indices = set(splits.X_train.index)
    validation_indices = set(splits.X_validation.index)
    test_indices = set(splits.X_test.index)
    if (
        train_indices & validation_indices
        or train_indices & test_indices
        or validation_indices & test_indices
    ):
        raise AssertionError("Split indices are not disjoint.")
