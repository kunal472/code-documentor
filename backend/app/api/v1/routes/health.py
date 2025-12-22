"""
Health Check Endpoint
Provides server status information.
"""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from datetime import datetime

from app.config.settings import Settings, get_settings

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    """Health check response model."""
    status: str
    timestamp: datetime
    version: str
    service: str


@router.get("/health", response_model=HealthResponse)
async def health_check(settings: Settings = Depends(get_settings)):
    """
    Health check endpoint.

    Returns:
        HealthResponse: Current server status
    """
    return HealthResponse(
        status="healthy",
        timestamp=datetime.utcnow(),
        version=settings.APP_VERSION,
        service=settings.APP_NAME
    )