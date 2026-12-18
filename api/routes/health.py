"""Health endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Request, Response, status

from api.database import check_database_connection
from api.schemas import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health(request: Request, response: Response) -> HealthResponse:
    """Report API, model, and database availability."""

    settings = request.app.state.settings
    database_connected = check_database_connection(request.app.state.engine)
    database_initialized = (
        database_connected
        and getattr(request.app.state, "database_initialization_error", None) is None
    )
    model_service = getattr(request.app.state, "model_service", None)
    model_loaded = model_service is not None
    active_model_version = (
        str(model_service.metadata["model_version"]) if model_loaded else settings.model_version
    )
    if not database_initialized:
        overall = "unhealthy"
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    elif not model_loaded:
        overall = "degraded"
    else:
        overall = "healthy"
    return HealthResponse(
        status=overall,
        model_loaded=model_loaded,
        database_connected=database_connected,
        database_initialized=database_initialized,
        model_version=active_model_version,
        environment=settings.app_env,
    )