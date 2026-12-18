"""Unit tests for transaction request validation and feature mapping."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from api.schemas import TransactionInput
from src.preprocessing import FEATURE_COLUMNS
from tests.conftest import LEGITIMATE_TRANSACTION


def test_lowercase_payload_maps_to_canonical_feature_order() -> None:
    transaction = TransactionInput(**LEGITIMATE_TRANSACTION)
    row = transaction.to_feature_row()

    assert list(row) == list(FEATURE_COLUMNS)
    assert row["Time"] == 0.0
    assert row["V28"] == LEGITIMATE_TRANSACTION["v28"]
    assert row["Amount"] == 149.62


def test_dataset_style_aliases_are_accepted() -> None:
    payload = {
        "Time": LEGITIMATE_TRANSACTION["time"],
        "Amount": LEGITIMATE_TRANSACTION["amount"],
        **{
            f"V{index}": LEGITIMATE_TRANSACTION[f"v{index}"]
            for index in range(1, 29)
        },
    }
    transaction = TransactionInput(**payload)

    assert transaction.amount == 149.62
    assert transaction.to_feature_row()["V1"] == LEGITIMATE_TRANSACTION["v1"]


def test_optional_aware_timestamp_is_preserved() -> None:
    transaction = TransactionInput(
        **LEGITIMATE_TRANSACTION, transaction_timestamp="2026-01-01T12:00:00+00:00"
    )
    assert transaction.transaction_timestamp is not None
    assert transaction.transaction_timestamp.tzinfo is not None


def test_missing_and_extra_fields_are_rejected() -> None:
    missing = dict(LEGITIMATE_TRANSACTION)
    missing.pop("v17")

    with pytest.raises(ValidationError):
        TransactionInput(**missing)
    with pytest.raises(ValidationError):
        TransactionInput(**LEGITIMATE_TRANSACTION, unexpected="value")


@pytest.mark.parametrize("amount", [-0.01, "not-a-number", "nan", "inf"])
def test_invalid_amount_values_are_rejected(amount: object) -> None:
    with pytest.raises(ValidationError):
        TransactionInput(**{**LEGITIMATE_TRANSACTION, "amount": amount})