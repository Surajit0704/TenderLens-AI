"""
Main API Router Module.

Aggregates all component routers under a unified API router hierarchy.
"""

from fastapi import APIRouter
from app.api.documents import router as documents_router
from app.api.health import router as health_router

api_router = APIRouter()

# Mount health check router
api_router.include_router(health_router)

# Mount document management router (upload, list, get details, delete)
api_router.include_router(documents_router)
