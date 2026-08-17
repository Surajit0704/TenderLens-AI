"""
Health Endpoint Response Schema Module.

Defines Pydantic models for structured health check endpoint responses.
"""

from pydantic import BaseModel, Field
from app.schemas.base import SuccessResponse


class HealthResponseData(BaseModel):
    """
    Data payload model for GET /health endpoint.
    """

    status: str = Field(
        ...,
        description="Health status indicator",
        examples=["healthy"],
    )
    app_name: str = Field(
        ...,
        description="Name of the application",
        examples=["TenderLens AI"],
    )
    version: str = Field(
        ...,
        description="Application version",
        examples=["0.1.0"],
    )
    environment: str = Field(
        ...,
        description="Runtime environment name",
        examples=["development"],
    )
    timestamp: str = Field(
        ...,
        description="Current server timestamp in ISO 8601 UTC format",
        examples=["2026-08-02T20:50:07Z"],
    )
    uptime: str = Field(
        ...,
        description="Human-readable server runtime duration since startup",
        examples=["0 days, 00:05:12"],
    )


class HealthResponse(SuccessResponse[HealthResponseData]):
    """Standardized envelope response for /health endpoint."""

    pass
