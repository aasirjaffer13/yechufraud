"""Database access for prediction history, explanations, and analytics."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import case, desc, func, or_, select
from sqlalchemy.orm import Session

from api.database.models import TransactionPrediction

EXPLANATION_CAVEAT = (
    "SHAP values describe how the model combined these inputs for this prediction. "
    "They are not evidence of causation, and the score is not a calibrated real-world "
    "fraud probability."
)


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def record_to_dict(
    record: TransactionPrediction, *, include_explanation: bool = False
) -> dict[str, Any]:
    """Serialize a database row without exposing raw transaction features."""

    payload: dict[str, Any] = {
        "id": record.id,
        "transaction_timestamp": _as_utc(record.transaction_timestamp),
        "prediction": bool(record.prediction),
        "fraud_probability": float(record.fraud_probability),
        "risk_category": record.risk_category,
        "model_version": record.model_version,
        "created_at": _as_utc(record.created_at),
    }
    if include_explanation and record.explanation_json:
        payload["explanation"] = json.loads(record.explanation_json)
    return payload


class PredictionRepository:
    """Persistence and aggregation operations for prediction history."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def add_many(self, payloads: list[dict[str, Any]]) -> list[TransactionPrediction]:
        """Persist predictions atomically and return refreshed ORM records."""

        records = [
            TransactionPrediction(
                transaction_timestamp=payload["transaction_timestamp"],
                prediction=payload["prediction"],
                fraud_probability=payload["fraud_probability"],
                risk_category=payload["risk_category"],
                model_version=payload["model_version"],
                created_at=payload["created_at"],
                explanation_json=payload.get("explanation_json"),
                explanation_base_value=payload.get("explanation_base_value"),
            )
            for payload in payloads
        ]
        try:
            self.session.add_all(records)
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise
        for record in records:
            self.session.refresh(record)
        return records

    def get(self, transaction_id: int) -> TransactionPrediction | None:
        """Return one prediction by primary key."""

        return self.session.get(TransactionPrediction, transaction_id)

    def list_predictions(
        self,
        *,
        limit: int = 20,
        offset: int = 0,
        prediction: bool | None = None,
        risk_category: str | None = None,
        model_version: str | None = None,
        search: str | None = None,
    ) -> tuple[list[TransactionPrediction], int]:
        """Return filtered, newest-first prediction history and total count."""

        conditions = []
        if prediction is not None:
            conditions.append(TransactionPrediction.prediction.is_(prediction))
        if risk_category:
            conditions.append(TransactionPrediction.risk_category == risk_category)
        if model_version:
            conditions.append(TransactionPrediction.model_version == model_version)
        if search and search.strip():
            term_text = search.strip()
            if term_text.isdigit():
                conditions.append(TransactionPrediction.id == int(term_text))
            else:
                term = f"%{term_text}%"
                conditions.append(
                    or_(
                        TransactionPrediction.risk_category.ilike(term),
                        TransactionPrediction.model_version.ilike(term),
                    )
                )

        total = int(
            self.session.scalar(
                select(func.count()).select_from(TransactionPrediction).where(*conditions)
            )
            or 0
        )
        statement = (
            select(TransactionPrediction)
            .where(*conditions)
            .order_by(desc(TransactionPrediction.id))
            .limit(limit)
            .offset(offset)
        )
        items = list(self.session.scalars(statement).all())
        return items, total

    def recent(self, limit: int = 5) -> list[TransactionPrediction]:
        """Return the most recent predictions."""

        statement = (
            select(TransactionPrediction)
            .order_by(desc(TransactionPrediction.id))
            .limit(limit)
        )
        return list(self.session.scalars(statement).all())

    def summary(self) -> dict[str, Any]:
        """Aggregate fraud prediction statistics from stored history."""

        totals = self.session.execute(
            select(
                func.count(TransactionPrediction.id),
                func.coalesce(
                    func.sum(case((TransactionPrediction.prediction.is_(True), 1), else_=0)),
                    0,
                ),
                func.coalesce(func.avg(TransactionPrediction.fraud_probability), 0.0),
            )
        ).one()
        total = int(totals[0])
        fraud_count = int(totals[1])
        average_probability = float(totals[2])

        risk_counts = {
            str(category): int(count)
            for category, count in self.session.execute(
                select(
                    TransactionPrediction.risk_category,
                    func.count(TransactionPrediction.id),
                ).group_by(TransactionPrediction.risk_category)
            ).all()
        }
        risk_distribution = [
            {"category": category, "count": risk_counts.get(category, 0)}
            for category in ("low", "medium", "high")
        ]

        day_expression = func.date(TransactionPrediction.created_at)
        activity_rows = self.session.execute(
            select(
                day_expression.label("day"),
                func.count(TransactionPrediction.id),
                func.coalesce(
                    func.sum(case((TransactionPrediction.prediction.is_(True), 1), else_=0)),
                    0,
                ),
                func.coalesce(func.avg(TransactionPrediction.fraud_probability), 0.0),
            )
            .group_by(day_expression)
            .order_by(desc(day_expression))
            .limit(14)
        ).all()
        activity = [
            {
                "date": str(row[0]),
                "total": int(row[1]),
                "fraud": int(row[2]),
                "average_probability": float(row[3]),
            }
            for row in reversed(activity_rows)
        ]
        return {
            "total_transactions": total,
            "potential_fraud_count": fraud_count,
            "legitimate_count": total - fraud_count,
            "average_fraud_probability": average_probability,
            "risk_distribution": risk_distribution,
            "activity": activity,
        }