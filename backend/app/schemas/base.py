"""
Standardized API Response Models Module.

Defines unified generic Pydantic models for success and error HTTP responses.
Conforms strictly to project engineering standards specified in ENGINEERING_GUIDE.md.
"""

from typing import Generic, List, Optional, TypeVar, Any
from pydantic import BaseModel, Field

T = TypeVar("T")


class ErrorDetail(BaseModel):
    """
    Standardized payload model for error metadata.
    """

    code: str = Field(
        ...,
        description="Machine-readable error classification code",
        examples=["NOT_FOUND", "VALIDATION_ERROR", "INTERNAL_SERVER_ERROR"],
    )
    details: Optional[Any] = Field(
        default=None,
        description="Additional technical or field-level validation details",
    )


class SuccessResponse(BaseModel, Generic[T]):
    """
    Standardized envelope for successful API responses.

    Example:
    {
      "success": true,
      "message": "Operation completed successfully.",
      "data": { ... },
      "request_id": "uuid-string"
    }
    """

    success: bool = Field(default=True, description="Success indicator boolean flag")
    message: str = Field(..., description="Human-readable description of the response outcome")
    data: Optional[T] = Field(default=None, description="Response payload data when request is successful")
    request_id: Optional[str] = Field(default=None, description="Unique trace request ID")


class ErrorResponse(BaseModel):
    """
    Standardized envelope for error API responses.

    Example:
    {
      "success": false,
      "message": "Resource not found.",
      "error": { "code": "NOT_FOUND", "details": null },
      "request_id": "uuid-string"
    }
    """

    success: bool = Field(default=False, description="Success indicator boolean flag")
    message: str = Field(..., description="Human-readable description of the response outcome")
    error: ErrorDetail = Field(..., description="Error detail payload when request fails")
    request_id: Optional[str] = Field(default=None, description="Unique trace request ID")


# Alias for backward compatibility
StandardResponse = SuccessResponse
