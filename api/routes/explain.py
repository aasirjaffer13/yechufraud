"""Global and transaction-level SHAP explanation endpoints."""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException, Path, Request, status
from sqlalchemy.orm import Session

from api.database import get_db
from api.routes.dependencies import require_model_service
from api.schemas import ExplanationResponse, GlobalExplanationResponse
from api.services import EXPLANATION_CAVEAT, PredictionRepository, record_to_dict

router = APIRouter(prefix="/explain", tags=["explainability"])


@router.get("/global", response_model=GlobalExplanationResponse)
def global_explanation(request: Request) -> GlobalExplanationResponse:
    """Return global SHAP feature importance bundled with the active model."""

    service = require_model_service(request)
    return GlobalExplanationResponse(
        model_version=str(service.metadata["model_version"]),
        global_explanation=service.global_explanation,
    )


@router.get("/{transaction_id}", response_model=ExplanationResponse)
def explain_transaction(
    transaction_id: int = Path(gt=0),
    session: Session = Depends(get_db),
) -> ExplanationResponse:
    """Return the SHAP explanation stored with a historical prediction."""

    record = PredictionRepository(session).get(transaction_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Prediction {transaction_id} was not found.",
        )
    if not record.explanation_json or record.explanation_base_value is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No explanation is stored for prediction {transaction_id}.",
        )
    base = record_to_dict(record)
    return ExplanationResponse(
        transaction_id=record.id,
        transaction_timestamp=base["transaction_timestamp"],
        created_at=base["created_at"],
        model_version=record.model_version,
        prediction=bool(record.prediction),
        fraud_probability=float(record.fraud_probability),
        risk_category=record.risk_category,
        base_value_log_odds=float(record.explanation_base_value),
        units="log-odds contribution toward the fraud class",
        contributions=json.loads(record.explanation_json),
        caveat=EXPLANATION_CAVEAT,
    )