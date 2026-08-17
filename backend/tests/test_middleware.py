"""
Middleware Tracing & Header Test Suite.

Validates Request ID generation, processing time duration measurement, and response header injection.
"""

import uuid
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_request_id_and_process_time_headers():
    """
    Test that every HTTP response contains X-Request-ID and X-Process-Time headers.
    """
    response = client.get("/api/v1/health")
    assert response.status_code == 200

    # 1. Assert Headers Exist
    assert "X-Request-ID" in response.headers
    assert "X-Process-Time" in response.headers

    # 2. Validate Request ID is a valid UUID
    request_id_header = response.headers["X-Request-ID"]
    val = uuid.UUID(request_id_header, version=4)
    assert str(val) == request_id_header

    # 3. Assert Response JSON payload request_id matches response header
    payload = response.json()
    assert payload["request_id"] == request_id_header

    # 4. Assert Process Time format
    process_time_header = response.headers["X-Process-Time"]
    assert process_time_header.endswith("s")
