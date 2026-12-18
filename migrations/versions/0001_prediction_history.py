"""Create prediction history table.

Revision ID: 0001_prediction_history
Revises:
Create Date: 2026-12-18
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0001_prediction_history"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create the prediction history table and query indexes."""

    op.create_table(
        "transaction_predictions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("transaction_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("prediction", sa.Boolean(), nullable=False),
        sa.Column("fraud_probability", sa.Float(), nullable=False),
        sa.Column("risk_category", sa.String(length=16), nullable=False),
        sa.Column("model_version", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("explanation_json", sa.Text(), nullable=True),
        sa.Column("explanation_base_value", sa.Float(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_predictions_created_at", "transaction_predictions", ["created_at"])
    op.create_index("ix_predictions_prediction", "transaction_predictions", ["prediction"])
    op.create_index(
        "ix_predictions_risk_category", "transaction_predictions", ["risk_category"]
    )
    op.create_index(
        "ix_predictions_model_version", "transaction_predictions", ["model_version"]
    )


def downgrade() -> None:
    """Drop the prediction history table and its indexes."""

    op.drop_index("ix_predictions_model_version", table_name="transaction_predictions")
    op.drop_index("ix_predictions_risk_category", table_name="transaction_predictions")
    op.drop_index("ix_predictions_prediction", table_name="transaction_predictions")
    op.drop_index("ix_predictions_created_at", table_name="transaction_predictions")
    op.drop_table("transaction_predictions")
