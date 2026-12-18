"""Model information and performance endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Request

from api.routes.dependencies import require_model_service
from api.schemas import ModelInfoResponse, ModelPerformanceResponse

router = APIRouter(prefix="/model", tags=["model"])


@router.get("/info", response_model=ModelInfoResponse)
def model_info(request: Request) -> ModelInfoResponse:
    """Return model version, thresholds, supported features, and global SHAP data."""

    service = require_model_service(request)
    return ModelInfoResponse(**service.info())


@router.get("/performance", response_model=ModelPerformanceResponse)
def model_performance(request: Request) -> ModelPerformanceResponse:
    """Return genuine validation/test metrics and model comparison records."""

    service = require_model_service(request)
    return ModelPerformanceResponse(**service.performance())