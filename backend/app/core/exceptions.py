"""
Global Exception Handlers Module.

Centralizes exception interception for FastAPI applications.
Converts HTTP exceptions, validation errors, and unhandled system errors into
standardized API response structures without leaking internal stack traces.
"""

import traceback
from typing import Union
from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.logging import get_logger
from app.schemas.base import ErrorDetail, ErrorResponse

logger = get_logger("exceptions")


async def http_exception_handler(request: Request, exc: Union[HTTPException, Exception]) -> JSONResponse:
    """
    Handles FastAPI / Starlette HTTPExceptions and status-code specific HTTP errors.
    """
    request_id = getattr(request.state, "request_id", None)
    status_code = getattr(exc, "status_code", status.HTTP_500_INTERNAL_SERVER_ERROR)
    detail = getattr(exc, "detail", "An error occurred processing the request.")

    logger.warning(
        f"HTTP Exception | ID: {request_id} | Status: {status_code} | Detail: {detail}"
    )

    error_response = ErrorResponse(
        success=False,
        message=str(detail) if isinstance(detail, str) else "HTTP error occurred.",
        error=ErrorDetail(
            code=f"HTTP_{status_code}",
            details=detail if not isinstance(detail, str) else None,
        ),
        request_id=request_id,
    )

    return JSONResponse(
        status_code=status_code,
        content=error_response.model_dump(),
        headers=getattr(exc, "headers", None),
    )


async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """
    Handles request input validation errors (HTTP 422 Unprocessable Entity).
    """
    request_id = getattr(request.state, "request_id", None)
    errors = exc.errors()
    logger.warning(f"Validation Error | ID: {request_id} | Errors: {errors}")

    error_response = ErrorResponse(
        success=False,
        message="Request input validation failed.",
        error=ErrorDetail(
            code="VALIDATION_ERROR",
            details=errors,
        ),
        request_id=request_id,
    )

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=error_response.model_dump(),
    )


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """
    Handles unexpected/unhandled server exceptions (HTTP 500 Internal Server Error).
    Logs detailed traceback internally while returning sanitized error response to clients.
    """
    request_id = getattr(request.state, "request_id", None)
    logger.error(
        f"Unhandled System Exception | ID: {request_id} | Error: {str(exc)}\n"
        f"{traceback.format_exc()}"
    )

    error_response = ErrorResponse(
        success=False,
        message="An internal server error occurred. Please try again later.",
        error=ErrorDetail(
            code="INTERNAL_SERVER_ERROR",
            details=None,  # Intentionally masked to hide internal stack details
        ),
        request_id=request_id,
    )

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=error_response.model_dump(),
    )


def register_exception_handlers(app: FastAPI) -> None:
    """
    Registers global exception handlers with the FastAPI application instance.
    """
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(404, http_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)
