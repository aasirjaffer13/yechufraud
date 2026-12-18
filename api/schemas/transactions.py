"""Pydantic request and response contracts for the YechuFraud API."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator

from src.preprocessing.schema import FEATURE_COLUMNS

RiskCategory = Literal["low", "medium", "high"]


class TransactionInput(BaseModel):
    """One transaction with all 30 model features.

    Canonical dataset names such as ``Time``, ``V1``, and ``Amount`` are accepted
    as aliases. Missing, extra, non-finite, or negative time/amount values are
    rejected before they reach the model.
    """

    model_config = ConfigDict(extra="forbid", populate_by_name=True, allow_inf_nan=False)

    time: float = Field(
        validation_alias=AliasChoices("time", "Time"),
        ge=0.0,
        le=1_000_000_000.0,
        description="Seconds elapsed in the source dataset time frame.",
    )
    v1: float = Field(validation_alias=AliasChoices("v1", "V1"), ge=-1e6, le=1e6)
    v2: float = Field(validation_alias=AliasChoices("v2", "V2"), ge=-1e6, le=1e6)
    v3: float = Field(validation_alias=AliasChoices("v3", "V3"), ge=-1e6, le=1e6)
    v4: float = Field(validation_alias=AliasChoices("v4", "V4"), ge=-1e6, le=1e6)
    v5: float = Field(validation_alias=AliasChoices("v5", "V5"), ge=-1e6, le=1e6)
    v6: float = Field(validation_alias=AliasChoices("v6", "V6"), ge=-1e6, le=1e6)
    v7: float = Field(validation_alias=AliasChoices("v7", "V7"), ge=-1e6, le=1e6)
    v8: float = Field(validation_alias=AliasChoices("v8", "V8"), ge=-1e6, le=1e6)
    v9: float = Field(validation_alias=AliasChoices("v9", "V9"), ge=-1e6, le=1e6)
    v10: float = Field(validation_alias=AliasChoices("v10", "V10"), ge=-1e6, le=1e6)
    v11: float = Field(validation_alias=AliasChoices("v11", "V11"), ge=-1e6, le=1e6)
    v12: float = Field(validation_alias=AliasChoices("v12", "V12"), ge=-1e6, le=1e6)
    v13: float = Field(validation_alias=AliasChoices("v13", "V13"), ge=-1e6, le=1e6)
    v14: float = Field(validation_alias=AliasChoices("v14", "V14"), ge=-1e6, le=1e6)
    v15: float = Field(validation_alias=AliasChoices("v15", "V15"), ge=-1e6, le=1e6)
    v16: float = Field(validation_alias=AliasChoices("v16", "V16"), ge=-1e6, le=1e6)
    v17: float = Field(validation_alias=AliasChoices("v17", "V17"), ge=-1e6, le=1e6)
    v18: float = Field(validation_alias=AliasChoices("v18", "V18"), ge=-1e6, le=1e6)
    v19: float = Field(validation_alias=AliasChoices("v19", "V19"), ge=-1e6, le=1e6)
    v20: float = Field(validation_alias=AliasChoices("v20", "V20"), ge=-1e6, le=1e6)
    v21: float = Field(validation_alias=AliasChoices("v21", "V21"), ge=-1e6, le=1e6)
    v22: float = Field(validation_alias=AliasChoices("v22", "V22"), ge=-1e6, le=1e6)
    v23: float = Field(validation_alias=AliasChoices("v23", "V23"), ge=-1e6, le=1e6)
    v24: float = Field(validation_alias=AliasChoices("v24", "V24"), ge=-1e6, le=1e6)
    v25: float = Field(validation_alias=AliasChoices("v25", "V25"), ge=-1e6, le=1e6)
    v26: float = Field(validation_alias=AliasChoices("v26", "V26"), ge=-1e6, le=1e6)
    v27: float = Field(validation_alias=AliasChoices("v27", "V27"), ge=-1e6, le=1e6)
    v28: float = Field(validation_alias=AliasChoices("v28", "V28"), ge=-1e6, le=1e6)
    amount: float = Field(
        validation_alias=AliasChoices("amount", "Amount"),
        ge=0.0,
        le=1_000_000_000.0,
        description="Transaction amount in the source dataset's currency units.",
    )
    transaction_timestamp: datetime | None = Field(
        default=None,
        description="Optional event time; defaults to the time the API receives the transaction.",
    )

    @field_validator("transaction_timestamp")
    @classmethod
    def require_timezone_aware_timestamp(cls, value: datetime | None) -> datetime | None:
        """Reject naive timestamps rather than silently guessing a timezone."""

        if value is not None and value.tzinfo is None:
            raise ValueError("transaction_timestamp must include a timezone offset.")
        return value

    def to_feature_row(self) -> dict[str, float]:
        """Return a row keyed by the exact model feature names."""

        return {
            feature: (
                self.time
                if feature == "Time"
                else self.amount
                if feature == "Amount"
                else getattr(self, feature.lower())
            )
            for feature in FEATURE_COLUMNS
        }


class BatchPredictionRequest(BaseModel):
    """Batch of transactions to score in one request."""

    model_config = ConfigDict(extra="forbid")
    transactions: list[TransactionInput] = Field(min_length=1, max_length=1_000)


class FeatureContribution(BaseModel):
    """One feature's SHAP contribution toward the fraud class."""

    feature: str
    contribution: float
    direction: Literal["increases_risk", "decreases_risk"]


class PredictionResponse(BaseModel):
    """Prediction for one stored transaction."""

    id: int
    transaction_timestamp: datetime
    prediction: bool
    fraud_probability: float
    risk_category: RiskCategory
    model_version: str
    created_at: datetime
    explanation: list[FeatureContribution] | None = None


class BatchPredictionResponse(BaseModel):
    """Prediction results for a batch request."""

    count: int
    predictions: list[PredictionResponse]


class TransactionListResponse(BaseModel):
    """Paginated prediction history."""

    items: list[PredictionResponse]
    total: int
    limit: int
    offset: int


class ExplanationResponse(BaseModel):
    """Human-readable local explanation stored with a prediction."""

    transaction_id: int
    transaction_timestamp: datetime
    created_at: datetime
    model_version: str
    prediction: bool
    fraud_probability: float
    risk_category: RiskCategory
    base_value_log_odds: float
    units: str
    contributions: list[FeatureContribution]
    caveat: str


class GlobalExplanationResponse(BaseModel):
    """Global SHAP feature importance from the artifact."""

    model_version: str
    global_explanation: dict[str, Any]


class HealthResponse(BaseModel):
    """Service health and dependency state."""

    status: Literal["healthy", "degraded", "unhealthy"]
    model_loaded: bool
    database_connected: bool
    database_initialized: bool
    model_version: str
    environment: str


class ModelInfoResponse(BaseModel):
    """Model identity, supported features, and thresholds."""

    model_name: str
    model_version: str
    model_type: str
    features: list[str]
    feature_count: int
    prediction_threshold: float
    risk_thresholds: dict[str, float]
    probability_calibrated: bool
    probability_note: str
    global_explanation: dict[str, Any]
    training_config: dict[str, Any]


class ModelPerformanceResponse(BaseModel):
    """Genuine validation/test evaluation data bundled with the model."""

    model_version: str
    validation: dict[str, Any]
    test: dict[str, Any]
    comparison: list[dict[str, Any]]
    evaluation_policy: str


class AnalyticsSummaryResponse(BaseModel):
    """Aggregated prediction-history statistics for the dashboard."""

    total_transactions: int
    potential_fraud_count: int
    legitimate_count: int
    average_fraud_probability: float
    risk_distribution: list[dict[str, Any]]
    recent_predictions: list[PredictionResponse]
    activity: list[dict[str, Any]]
    model_version: str


class ErrorDetail(BaseModel):
    """Error body returned by exception handlers."""

    code: str
    message: str
    details: Any | None = None


class ErrorResponse(BaseModel):
    """Uniform error envelope."""

    error: ErrorDetail