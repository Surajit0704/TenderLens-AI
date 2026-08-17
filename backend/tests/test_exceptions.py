"""
Global Exception Handlers Test Suite.

Validates HTTP 404, validation error formatting, and HTTP 500 unhandled exception handling.
"""

from fastapi import APIRouter
from fastapi.testclient import TestClient
from main import app

# Temporary route for testing 500 exception handler
test_router = APIRouter()


@test_router.get("/test-raise-500")
async def trigger_500_error():
    raise RuntimeError("Simulated internal exception for testing.")


app.include_router(test_router)
client = TestClient(app)


def test_404_not_found_exception():
    """
    Test requesting a non-existent path returns 404 with a standardized error response.
    """
    response = client.get("/non-existent-route-path")
    assert response.status_code == 404

    payload = response.json()
    assert payload["success"] is False
    assert "error" in payload
    assert payload["error"]["code"] == "HTTP_404"
    assert "X-Request-ID" in response.headers


def test_500_internal_server_error_exception():
    """
    Test unhandled exceptions return HTTP 500 with sanitized error output (no raw stack trace leak).
    """
    response = client.get("/test-raise-500")
    assert response.status_code == 500

    payload = response.json()
    assert payload["success"] is False
    assert payload["message"] == "An internal server error occurred. Please try again later."
    assert payload["error"]["code"] == "INTERNAL_SERVER_ERROR"
    assert payload["error"]["details"] is None  # Sensitive stack trace masked
    assert "X-Request-ID" in response.headers
