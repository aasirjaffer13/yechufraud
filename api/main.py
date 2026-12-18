"""YechuFraud FastAPI application entrypoint."""

from __future__ import annotations

import logging
import re
import time
import uuid
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException

from api.config import Settings, get_settings
from api.database import build_engine, build_session_factory, init_database
from api.logging_config import configure_logging
from api.routes import api_router
from api.services import ModelService

logger = logging.getLogger("yechufraud.app")
REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9._-]{1,64}$")


def _public_validation_errors(errors: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return validation details without echoing submitted transaction values."""

    return [
        {
            "type": error.get("type"),
            "loc": list(error.get("loc", [])),
            "msg": error.get("msg"),
        }
        for error in errors
    ]


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create an application instance with isolated settings for testing/deployment."""

    app_settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        configure_logging(app_settings.log_level)
        engine = build_engine(app_settings.database_url)
        application.state.engine = engine
        application.state.session_factory = build_session_factory(engine)
        application.state.settings = app_settings
        application.state.database_initialization_error = None
        try:
            init_database(engine)
        except Exception as error:
            application.state.database_initialization_error = str(error)
            logger.error(
                "database_initialization_failed",
                extra={"fields": {"reason": str(error)}},
            )
        application.state.model_service = None
        application.state.model_load_error = None
        try:
            application.state.model_service = ModelService(
                app_settings.artifact_path,
                prediction_threshold=app_settings.prediction_threshold,
                risk_medium_threshold=app_settings.risk_medium_threshold,
                risk_high_threshold=app_settings.risk_high_threshold,
            )
            logger.info(
                "model_loaded",
                extra={
                    "fields": {
                        "model_version": application.state.model_service.metadata["model_version"],
                        "artifact_path": str(app_settings.artifact_path),
                    }
                },
            )
        except Exception as error:  # The API stays up and reports a degraded health state.
            application.state.model_load_error = str(error)
            logger.error(
                "model_load_failed",
                extra={"fields": {"artifact_path": str(app_settings.artifact_path), "reason": str(error)}},
            )
        yield
        engine.dispose()

    app = FastAPI(
        title=app_settings.app_name,
        version="1.0.0",
        description=(
            "YechuFraud ? Explainable Machine Learning for Intelligent Financial Fraud "
            "Detection. Model outputs are uncalibrated prototype scores, not production "
            "banking authorization decisions."
        ),
        lifespan=lifespan,
    )
    app.state.settings = app_settings
    app.add_middleware(
        CORSMiddleware,
        allow_origins=app_settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def request_logging(request: Request, call_next: Any) -> Any:
        supplied_request_id = request.headers.get("X-Request-ID", "").strip()
        request_id = (
            supplied_request_id
            if REQUEST_ID_PATTERN.fullmatch(supplied_request_id)
            else str(uuid.uuid4())
        )
        request.state.request_id = request_id
        started = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            logger.exception(
                "request_failed",
                extra={
                    "fields": {
                        "request_id": request_id,
                        "method": request.method,
                        "path": request.url.path,
                        "duration_ms": round((time.perf_counter() - started) * 1000, 2),
                    }
                },
            )
            raise
        duration_ms = round((time.perf_counter() - started) * 1000, 2)
        response.headers["X-Request-ID"] = request_id
        logger.info(
            "request_completed",
            extra={
                "fields": {
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": response.status_code,
                    "duration_ms": duration_ms,
                }
            },
        )
        return response

    @app.middleware("http")
    async def security_headers(request: Request, call_next: Any) -> Any:
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        response.headers.setdefault("Cache-Control", "no-store")
        return response

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exception: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "code": "validation_error",
                    "message": "Request validation failed. Check missing, extra, or invalid fields.",
                    "details": _public_validation_errors(exception.errors()),
                }
            },
        )

    @app.exception_handler(SQLAlchemyError)
    async def database_exception_handler(
        request: Request, exception: SQLAlchemyError
    ) -> JSONResponse:
        logger.exception(
            "database_error",
            extra={"fields": {"request_id": getattr(request.state, "request_id", None)}},
        )
        return JSONResponse(
            status_code=503,
            content={
                "error": {
                    "code": "database_unavailable",
                    "message": "The prediction history database is temporarily unavailable.",
                    "details": None,
                }
            },
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        request: Request, exception: StarletteHTTPException
    ) -> JSONResponse:
        code = "not_found" if exception.status_code == 404 else "http_error"
        return JSONResponse(
            status_code=exception.status_code,
            content={"error": {"code": code, "message": str(exception.detail), "details": None}},
            headers=getattr(exception, "headers", None),
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exception: Exception) -> JSONResponse:
        logger.exception(
            "unhandled_error",
            extra={"fields": {"request_id": getattr(request.state, "request_id", None)}},
        )
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "internal_error",
                    "message": "An unexpected error occurred while processing the request.",
                    "details": None,
                }
            },
        )

    @app.get("/", include_in_schema=False)
    def root() -> dict[str, str]:
        return {
            "name": app_settings.app_name,
            "docs": "/docs",
            "health": "/health",
            "disclaimer": (
                "Decision-support prototype only; predictions are not production "
                "banking fraud authorization decisions."
            ),
        }

    app.include_router(api_router)
    return app


app = create_app()