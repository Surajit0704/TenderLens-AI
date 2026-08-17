"""
Request Lifecycle Middleware Module.

Provides custom ASGI middleware components for Request ID tracing, request processing duration,
and centralized request/response HTTP logging.
"""

import time
import uuid
from typing import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.exceptions import unhandled_exception_handler
from app.core.logging import get_logger

logger = get_logger("http")


class RequestLifecycleMiddleware(BaseHTTPMiddleware):
    """
    Middleware that manages HTTP request tracing and performance monitoring:
    1. Generates a unique Request ID (UUID4) and attaches it to request.state.request_id.
    2. Measures total processing duration.
    3. Adds 'X-Request-ID' and 'X-Process-Time' headers to the outgoing response.
    4. Logs HTTP request metadata (Method, Path, Status Code, Duration, Client IP, Request ID)
       via the centralized logging system.
    5. Safely intercepts unhandled exceptions to return a standardized error response.
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Step 1: Assign Request ID
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id

        # Step 2: Extract Client IP Address safely
        client_ip = request.client.host if request.client else "unknown"

        # Step 3: Record start time
        start_time = time.perf_counter()

        try:
            # Step 4: Process downstream route / middleware
            response = await call_next(request)
        except Exception as exc:
            # Step 5: Catch unhandled runtime exception, format standardized 500 error
            process_time = time.perf_counter() - start_time
            process_time_str = f"{process_time:.4f}s"
            logger.error(
                f"Request Failed | ID: {request_id} | Client: {client_ip} | "
                f"Method: {request.method} | Path: {request.url.path} | "
                f"Duration: {process_time_str} | Error: {str(exc)}"
            )
            response = await unhandled_exception_handler(request, exc)

        # Step 6: Calculate execution time
        process_time = time.perf_counter() - start_time
        process_time_str = f"{process_time:.4f}s"

        # Step 7: Inject response tracing headers
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time"] = process_time_str

        # Step 8: Log HTTP request details cleanly
        logger.info(
            f"HTTP Request | ID: {request_id} | Client: {client_ip} | "
            f"Method: {request.method} | Path: {request.url.path} | "
            f"Status: {response.status_code} | Duration: {process_time_str}"
        )

        return response
