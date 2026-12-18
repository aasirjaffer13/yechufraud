"""Dataset schema and validation for the European credit-card dataset."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import pandas as pd

TARGET_COLUMN = "Class"
PCA_FEATURES = tuple(f"V{index}" for index in range(1, 29))
FEATURE_COLUMNS = ("Time", *PCA_FEATURES, "Amount")
EXPECTED_COLUMNS = (*FEATURE_COLUMNS, TARGET_COLUMN)


class DataValidationError(ValueError):
    """Raised when transaction data violates the expected dataset contract."""


@dataclass(frozen=True)
class DatasetValidationReport:
    """Compact quality report generated while validating a dataset."""

    rows: int
    columns: int
    missing_values: int
    infinite_feature_values: int
    exact_duplicate_rows: int
    duplicate_feature_rows: int
    legitimate_transactions: int
    fraudulent_transactions: int

    def to_dict(self) -> dict[str, int]:
        """Return a JSON-serializable representation of the report."""

        return asdict(self)


def load_creditcard_dataset(path: str | Path) -> pd.DataFrame:
    """Load and validate the original credit-card CSV.

    Parameters
    ----------
    path:
        Location of the original ``creditcard.csv`` file.

    Returns
    -------
    pandas.DataFrame
        Validated data in the canonical column order.
    """

    dataset_path = Path(path)
    if not dataset_path.is_file():
        raise FileNotFoundError(
            f"Dataset not found at {dataset_path}. Place creditcard.csv in data/raw/."
        )

    frame = pd.read_csv(dataset_path)
    validate_creditcard_dataset(frame)
    return frame.loc[:, EXPECTED_COLUMNS]


def validate_creditcard_dataset(frame: pd.DataFrame) -> DatasetValidationReport:
    """Validate schema, numeric values, and the binary target.

    Validation is intentionally strict so malformed data cannot silently enter an
    experiment. Duplicate rows are reported but are not modified by this function.
    """

    if frame.empty:
        raise DataValidationError("The dataset is empty.")

    missing_columns = sorted(set(EXPECTED_COLUMNS) - set(frame.columns))
    unexpected_columns = sorted(set(frame.columns) - set(EXPECTED_COLUMNS))
    if missing_columns or unexpected_columns:
        raise DataValidationError(
            "Dataset columns do not match the expected schema. "
            f"Missing: {missing_columns or 'none'}; "
            f"unexpected: {unexpected_columns or 'none'}."
        )

    non_numeric = [
        column
        for column in EXPECTED_COLUMNS
        if not pd.api.types.is_numeric_dtype(frame[column])
    ]
    if non_numeric:
        raise DataValidationError(f"Non-numeric columns found: {non_numeric}.")

    missing_values = int(frame.loc[:, EXPECTED_COLUMNS].isna().sum().sum())
    if missing_values:
        raise DataValidationError(f"Dataset contains {missing_values} missing values.")

    feature_array = frame.loc[:, FEATURE_COLUMNS].to_numpy(dtype=np.float64)
    infinite_values = int(np.isinf(feature_array).sum())
    if infinite_values:
        raise DataValidationError(
            f"Dataset contains {infinite_values} infinite feature values."
        )

    target_values = set(frame[TARGET_COLUMN].unique().tolist())
    if not target_values.issubset({0, 1}) or target_values != {0, 1}:
        raise DataValidationError(
            f"Target must contain both binary values 0 and 1; found {target_values}."
        )

    class_counts = frame[TARGET_COLUMN].value_counts()
    return DatasetValidationReport(
        rows=len(frame),
        columns=len(frame.columns),
        missing_values=missing_values,
        infinite_feature_values=infinite_values,
        exact_duplicate_rows=int(frame.duplicated().sum()),
        duplicate_feature_rows=int(frame.duplicated(subset=FEATURE_COLUMNS).sum()),
        legitimate_transactions=int(class_counts.get(0, 0)),
        fraudulent_transactions=int(class_counts.get(1, 0)),
    )
