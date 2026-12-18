"""Prediction repository and database aggregation tests."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from api.database import build_engine, build_session_factory, init_database
from api.services import PredictionRepository


@pytest.fixture()
def repository(tmp_path: Path) -> PredictionRepository:
    engine = build_engine(f"sqlite:///{tmp_path / 'repository.db'}")
    init_database(engine)
    session = build_session_factory(engine)()
    try:
        yield PredictionRepository(session)
    finally:
        session.close()
        engine.dispose()


def payload(index: int, *, probability: float, risk: str, prediction: bool) -> dict:
    now = datetime.now(timezone.utc) + timedelta(seconds=index)
    return {
        "transaction_timestamp": now,
        "prediction": prediction,
        "fraud_probability": probability,
        "risk_category": risk,
        "model_version": "1.0.0",
        "created_at": now,
        "explanation_json": '[{"feature":"V17","contribution":0.2,"direction":"increases_risk"}]',
        "explanation_base_value": -3.2,
    }


def test_repository_persists_and_aggregates(repository: PredictionRepository) -> None:
    records = repository.add_many(
        [
            payload(1, probability=0.9, risk="high", prediction=True),
            payload(2, probability=0.4, risk="medium", prediction=False),
            payload(3, probability=0.05, risk="low", prediction=False),
        ]
    )

    assert [record.id for record in records] == [1, 2, 3]
    items, total = repository.list_predictions(limit=2, offset=0)
    assert total == 3
    assert [item.id for item in items] == [3, 2]

    summary = repository.summary()
    assert summary["total_transactions"] == 3
    assert summary["potential_fraud_count"] == 1
    assert summary["legitimate_count"] == 2
    assert summary["risk_distribution"] == [
        {"category": "low", "count": 1},
        {"category": "medium", "count": 1},
        {"category": "high", "count": 1},
    ]
    assert len(summary["activity"]) == 1


def test_repository_filters_and_searches(repository: PredictionRepository) -> None:
    repository.add_many(
        [
            payload(1, probability=0.9, risk="high", prediction=True),
            payload(2, probability=0.1, risk="low", prediction=False),
        ]
    )

    high, high_total = repository.list_predictions(risk_category="high")
    searched, search_total = repository.list_predictions(search="high")
    paged, total = repository.list_predictions(limit=1, offset=1)

    assert high_total == 1 and high[0].risk_category == "high"
    assert search_total == 1 and searched[0].id == 1
    assert total == 2 and len(paged) == 1


def test_repository_rolls_back_invalid_insert(repository: PredictionRepository) -> None:
    invalid = payload(1, probability=0.9, risk="high", prediction=True)
    invalid["fraud_probability"] = None

    with pytest.raises(Exception):
        repository.add_many([invalid])

    _, total = repository.list_predictions()
    assert total == 0