"""
Application Constants Module.

Centralized registry for application-wide reusable constants.
Avoids magic strings and hardcoded literals across the backend.
"""

from typing import Final, Set

# Application Metadata Defaults
APP_NAME_DEFAULT: Final[str] = "TenderLens AI"
APP_VERSION_DEFAULT: Final[str] = "0.1.0"
DEFAULT_ENVIRONMENT: Final[str] = "development"

# Routing Constants
DEFAULT_API_PREFIX: Final[str] = "/api/v1"
HEALTH_ENDPOINT_PATH: Final[str] = "/health"

# Health Status Identifiers
HEALTH_STATUS_HEALTHY: Final[str] = "healthy"
HEALTH_STATUS_UNHEALTHY: Final[str] = "unhealthy"

# Directory Name Defaults
DEFAULT_UPLOAD_DIR_NAME: Final[str] = "uploads"
DEFAULT_VECTOR_STORE_DIR_NAME: Final[str] = "vector_store"
DEFAULT_LOG_DIR_NAME: Final[str] = "logs"

# Document Validation Constants
SUPPORTED_FILE_EXTENSIONS: Final[Set[str]] = {".pdf"}
SUPPORTED_MIME_TYPES: Final[Set[str]] = {"application/pdf"}
MAX_UPLOAD_SIZE_BYTES: Final[int] = 50 * 1024 * 1024  # 50 MB limit
