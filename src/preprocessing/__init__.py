"""Data validation and leakage-aware preprocessing components."""

from src.preprocessing.schema import (
    EXPECTED_COLUMNS,
    FEATURE_COLUMNS,
    PCA_FEATURES,
    TARGET_COLUMN,
    DataValidationError,
    DatasetValidationReport,
    load_creditcard_dataset,
    validate_creditcard_dataset,
)
from src.preprocessing.split import (
    DatasetSplits,
    chronological_train_validation_test_split,
    remove_exact_duplicates,
    stratified_train_validation_test_split,
)
from src.preprocessing.transformers import (
    build_feature_selector,
    build_model_pipeline,
    build_preprocessor,
)

__all__ = [
    "EXPECTED_COLUMNS",
    "FEATURE_COLUMNS",
    "PCA_FEATURES",
    "TARGET_COLUMN",
    "DataValidationError",
    "DatasetSplits",
    "DatasetValidationReport",
    "build_feature_selector",
    "build_model_pipeline",
    "build_preprocessor",
    "chronological_train_validation_test_split",
    "load_creditcard_dataset",
    "remove_exact_duplicates",
    "stratified_train_validation_test_split",
    "validate_creditcard_dataset",
]
