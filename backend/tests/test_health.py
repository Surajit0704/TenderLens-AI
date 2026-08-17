"""
Health Endpoint Integration Test Suite.

Validates health check response payload contract, standardized envelope structure,
and lifespan uptime calculation.
"""

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_health_endpoint_success():
    """
    Test GET /api/v1/health returns HTTP 200 and complies with SuccessResponse[HealthResponseData].
    """
    response = client.get("/api/v1/health")
    assert response.status_code == 200

    payload = response.json()
    assert payload["success"] is True
    assert payload["message"] == "Health check completed successfully."
    assert payload["request_id"] is not None
    assert "error" not in payload

    data = payload["data"]
    assert data["status"] == "healthy"
    assert data["app_name"] == "TenderLens AI"
    assert data["version"] == "0.1.0"
    assert data["environment"] == "development"
    assert "timestamp" in data
    assert "uptime" in data


def test_unversioned_health_returns_404():
    """
    Test GET /health returns HTTP 404 since unversioned routes are unmounted.
    """
    response = client.get("/health")
    assert response.status_code == 404
