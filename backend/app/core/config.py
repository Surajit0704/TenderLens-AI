"""
Centralized Configuration Management Module.

Uses Pydantic Settings to load, validate, and manage application configuration
from environment variables and .env file.
"""

from pathlib import Path
from typing import List, Optional, Union
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.constants import (
    APP_NAME_DEFAULT,
    APP_VERSION_DEFAULT,
    DEFAULT_API_PREFIX,
    DEFAULT_ENVIRONMENT,
    DEFAULT_LOG_DIR_NAME,
    DEFAULT_UPLOAD_DIR_NAME,
    DEFAULT_VECTOR_STORE_DIR_NAME,
    MAX_UPLOAD_SIZE_BYTES as DEFAULT_MAX_UPLOAD_SIZE,
    SUPPORTED_FILE_EXTENSIONS as DEFAULT_ALLOWED_EXTENSIONS,
    SUPPORTED_MIME_TYPES as DEFAULT_ALLOWED_MIMES,
)


class Settings(BaseSettings):
    """
    Application Settings loaded from environment variables and .env file.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Core Application Settings
    APP_NAME: str = Field(default=APP_NAME_DEFAULT, description="Name of the application")
    VERSION: str = Field(default=APP_VERSION_DEFAULT, description="Application semantic version")
    ENVIRONMENT: str = Field(default=DEFAULT_ENVIRONMENT, description="Runtime environment")
    DEBUG: bool = Field(default=True, description="Debug mode flag")
    API_PREFIX: str = Field(default=DEFAULT_API_PREFIX, description="Global API route prefix")

    # CORS Configuration
    ALLOWED_ORIGINS: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:5173", "http://127.0.0.1:3000", "http://127.0.0.1:5173"],
        description="Allowed origins for CORS policy",
    )

    # Storage Configuration & Upload Validation Constraints
    UPLOAD_DIR: str = Field(default=DEFAULT_UPLOAD_DIR_NAME, description="Directory for uploaded tender documents")
    VECTOR_STORE_DIR: str = Field(default=DEFAULT_VECTOR_STORE_DIR_NAME, description="Directory for FAISS vector index")
    DATA_DIR: str = Field(default="data", description="Directory for application data and metadata persistence")
    METADATA_FILE: str = Field(default="data/metadata.json", description="JSON file path for document metadata storage")

    MAX_UPLOAD_SIZE_BYTES: int = Field(default=DEFAULT_MAX_UPLOAD_SIZE, description="Maximum allowed upload size in bytes")
    ALLOWED_FILE_EXTENSIONS: List[str] = Field(
        default=list(DEFAULT_ALLOWED_EXTENSIONS), description="Allowed document file extensions"
    )
    ALLOWED_MIME_TYPES: List[str] = Field(
        default=list(DEFAULT_ALLOWED_MIMES), description="Allowed document MIME types"
    )

    # Logging Settings
    LOG_DIR: str = Field(default=DEFAULT_LOG_DIR_NAME, description="Directory for log files")
    LOG_LEVEL: str = Field(default="INFO", description="Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)")

    # RAG & Text Chunking Settings
    CHUNK_SIZE: int = Field(default=1000, description="Default chunk size in characters for recursive splitter")
    CHUNK_OVERLAP: int = Field(default=200, description="Default chunk overlap in characters for recursive splitter")

    # OpenRouter Configuration (Placeholders for future AI/RAG sprints)
    OPENROUTER_API_KEY: Optional[str] = Field(default=None, description="OpenRouter API Key placeholder")
    OPENROUTER_MODEL: str = Field(default="anthropic/claude-3.5-sonnet", description="OpenRouter model name placeholder")
    OPENROUTER_BASE_URL: str = Field(default="https://openrouter.ai/api/v1", description="OpenRouter base URL placeholder")

    @field_validator("ALLOWED_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        """Parses CORS origins from string or list."""
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",") if i.strip()]
        return v

    @property
    def upload_path(self) -> Path:
        return Path(self.UPLOAD_DIR)

    @property
    def vector_store_path(self) -> Path:
        return Path(self.VECTOR_STORE_DIR)

    @property
    def data_path(self) -> Path:
        return Path(self.DATA_DIR)

    @property
    def metadata_file_path(self) -> Path:
        return Path(self.METADATA_FILE)

    @property
    def log_path(self) -> Path:
        return Path(self.LOG_DIR)


def get_settings() -> Settings:
    return Settings()
