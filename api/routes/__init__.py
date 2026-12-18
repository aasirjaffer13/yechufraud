"""Aggregate API router."""

from fastapi import APIRouter

from api.routes import explain, health, model, predictions

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(model.router)
api_router.include_router(predictions.router)
api_router.include_router(explain.router)

__all__ = ["api_router"]