"""Shared route dependencies."""

from __future__ import annotations

from fastapi import HTTPException, Request, status

from api.services import ModelService


def require_model_service(request: Request) -> ModelService:
    """Return the loaded model or a clear 503 when artifacts are unavailable."""

    service: ModelService | None = getattr(request.app.state, "model_service", None)
    if service is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Model artifacts are unavailable. Train and place the versioned artifacts first.",
        )
    return service