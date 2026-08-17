"""
Application Runner Script.

CLI entry point for running the Uvicorn development/production server programmatically.
"""

import sys
from pathlib import Path

# Ensure backend directory is in Python path for direct script execution
sys.path.insert(0, str(Path(__file__).parent))

import uvicorn
from app.core.config import get_settings


def main() -> None:
    """Runs the FastAPI application using Uvicorn."""
    settings = get_settings()

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower(),
    )


if __name__ == "__main__":
    main()
