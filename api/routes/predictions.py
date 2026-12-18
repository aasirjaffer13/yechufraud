"""Prediction, history, and analytics endpoints."""

from __future__ import annotations

import logging
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from api.database import get_db
from api.routes.dependencies import require_model_service
from api.schemas import (
    AnalyticsSummaryResponse,
    BatchPredictionRequest,
    BatchPredictionResponse,
    PredictionResponse,
    TransactionInput,
    TransactionListResponse,
)
from api.services import PredictionRepository, record_to_dict

router = APIRouter(tags=["predictions"])
logger = logging.getLogger("yechufraud.predictions")


@router.post("/predict", response_model=PredictionResponse, status_code=status.HTTP_201_CREATED)
def predict(
    transaction: TransactionInput,
    request: Request,
    session: Session = Depends(get_db),
) -> PredictionResponse:
    """Score one transaction, persist the result, and return local SHAP contributions."""

    service = require_model_service(request)
    payloads = service.predict(BatchPredictionRequest(transactions=[transaction]))
    records = PredictionRepository(session).add_many(payloads)
    record = records[0]
    logger.info(
        "prediction_created",
        extra={
            "fields": {
                "transaction_id": record.id,
                "prediction": bool(record.prediction),
                "risk_category": record.risk_category,
                "model_version": record.model_version,
            }
        },
    )
    return PredictionResponse(**record_to_dict(record, include_explanation=True))


@router.post(
    "/predict/batch",
    response_model=BatchPredictionResponse,
    status_code=status.HTTP_201_CREATED,
)
def predict_batch(
    batch: BatchPredictionRequest,
    request: Request,
    session: Session = Depends(get_db),
) -> BatchPredictionResponse:
    """Score and persist a batch of transactions."""

    service = require_model_service(request)
    payloads = service.predict(batch)
    records = PredictionRepository(session).add_many(payloads)
    logger.info(
        "batch_prediction_created",
        extra={"fields": {"count": len(records), "model_version": service.metadata["model_version"]}},
    )
    return BatchPredictionResponse(
        count=len(records),
        predictions=[
            PredictionResponse(**record_to_dict(record, include_explanation=True))
            for record in records
        ],
    )


@router.get("/transactions", response_model=TransactionListResponse, response_model_exclude_none=True)
def list_transactions(
    session: Session = Depends(get_db),
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
    prediction: bool | None = None,
    risk_category: Literal["low", "medium", "high"] | None = None,
    model_version: Annotated[str | None, Query(max_length=32)] = None,
    search: Annotated[str | None, Query(max_length=100)] = None,
) -> TransactionListResponse:
    """Return prediction history with filtering, search, and pagination."""

    items, total = PredictionRepository(session).list_predictions(
        limit=limit,
        offset=offset,
        prediction=prediction,
        risk_category=risk_category,
        model_version=model_version,
        search=search,
    )
    return TransactionListResponse(
        items=[record_to_dict(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/analytics/summary", response_model=AnalyticsSummaryResponse)
def analytics_summary(
    request: Request,
    session: Session = Depends(get_db),
) -> AnalyticsSummaryResponse:
    """Return fraud prediction statistics and recent activity."""

    service = require_model_service(request)
    repository = PredictionRepository(session)
    summary = repository.summary()
    return AnalyticsSummaryResponse(
        **summary,
        recent_predictions=[record_to_dict(item) for item in repository.recent(limit=5)],
        model_version=str(service.metadata["model_version"]),
    )