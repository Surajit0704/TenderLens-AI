"""
Health Check API Route Module.

Exposes GET /health endpoint to verify application operational status and uptime.
Adheres strictly to thin API route design principles.
"""

from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, Request, status

from app.core.config import Settings
from app.core.constants import HEALTH_STATUS_HEALTHY
from app.core.dependencies import get_app_start_time, get_settings
from app.schemas.health import HealthResponse, HealthResponseData

router = APIRouter(tags=["Health"])


def _format_uptime(start_time: Optional[datetime]) -> str:
    """
    Formats elapsed runtime since application startup into a human-readable string.
    """
    if not start_time:
        return "0 days, 00:00:00"

    now = datetime.now(timezone.utc)
    delta = now - start_time

    days = delta.days
    hours, remainder = divmod(delta.seconds, 3600)
    minutes, seconds = divmod(remainder, 60)

    return f"{days} days, {hours:02d}:{minutes:02d}:{seconds:02d}"


@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Application Health Check",
    description="Returns operational status, environment configuration, timestamp, and runtime uptime.",
)
async def health_check(
    request: Request,
    settings: Settings = Depends(get_settings),
    start_time: Optional[datetime] = Depends(get_app_start_time),
) -> HealthResponse:
    """
    Health check route endpoint.

    Inputs: Request context (for request_id), Injected Settings, and app startup timestamp.
    Output: Standardized HealthResponse envelope model.
    """
    current_utc = datetime.now(timezone.utc)
    request_id = getattr(request.state, "request_id", None)

    health_data = HealthResponseData(
        status=HEALTH_STATUS_HEALTHY,
        app_name=settings.APP_NAME,
        version=settings.VERSION,
        environment=settings.ENVIRONMENT,
        timestamp=current_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        uptime=_format_uptime(start_time),
    )

    return HealthResponse(
        success=True,
        message="Health check completed successfully.",
        data=health_data,
        request_id=request_id,
    )
