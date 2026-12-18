"""Alembic migration behavior and schema integrity tests."""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import inspect, text

from api.database import build_engine, init_database


def test_migrations_create_expected_schema_and_are_idempotent(tmp_path: Path) -> None:
    engine = build_engine(f"sqlite:///{tmp_path / 'migration.db'}")
    try:
        init_database(engine)
        init_database(engine)

        inspector = inspect(engine)
        assert "transaction_predictions" in inspector.get_table_names()
        assert "alembic_version" in inspector.get_table_names()

        columns = {column["name"] for column in inspector.get_columns("transaction_predictions")}
        assert columns == {
            "id",
            "transaction_timestamp",
            "prediction",
            "fraud_probability",
            "risk_category",
            "model_version",
            "created_at",
            "explanation_json",
            "explanation_base_value",
        }
        indexes = {index["name"] for index in inspector.get_indexes("transaction_predictions")}
        assert {
            "ix_predictions_created_at",
            "ix_predictions_prediction",
            "ix_predictions_risk_category",
            "ix_predictions_model_version",
        }.issubset(indexes)
        with engine.connect() as connection:
            revision = connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
        assert revision == "0001_prediction_history"
    finally:
        engine.dispose()