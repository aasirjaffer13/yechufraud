"""SQLAlchemy ORM models for prediction history and analytics."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, Index, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def utc_now() -> datetime:
    """Return a timezone-aware UTC timestamp."""

    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    """Declarative base for YechuFraud database models."""


class TransactionPrediction(Base):
    """Stored prediction metadata.

    Sensitive raw feature values are intentionally not persisted. Only the
    prediction outcome and compact SHAP contributions are retained.
    """

    __tablename__ = "transaction_predictions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    transaction_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    prediction: Mapped[bool] = mapped_column(Boolean, nullable=False)
    fraud_probability: Mapped[float] = mapped_column(Float, nullable=False)
    risk_category: Mapped[str] = mapped_column(String(16), nullable=False)
    model_version: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    explanation_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    explanation_base_value: Mapped[float | None] = mapped_column(Float, nullable=True)

    __table_args__ = (
        Index("ix_predictions_created_at", "created_at"),
        Index("ix_predictions_prediction", "prediction"),
        Index("ix_predictions_risk_category", "risk_category"),
        Index("ix_predictions_model_version", "model_version"),
    )