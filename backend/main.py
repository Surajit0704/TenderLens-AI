"""
FastAPI Application Entry Point.

Initializes FastAPI application instance, lifespan events, centralized logging,
CORS configuration, custom request lifecycle middleware, global exception handlers,
and router registration.
"""

from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import get_logger, setup_logging
from app.core.middleware import RequestLifecycleMiddleware


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    FastAPI lifespan context manager replacing deprecated startup/shutdown event handlers.

    Startup Sequence:
    1. Load application settings.
    2. Initialize centralized logging.
    3. Store application start timestamp in app.state.
    4. Automatically ensure upload and vector store storage directories exist.
    5. Log successful startup configuration.

    Shutdown Sequence:
    1. Log graceful shutdown message.
    """
    settings = get_settings()

    # Initialize Logging Foundation
    setup_logging(log_level=settings.LOG_LEVEL, log_dir=settings.LOG_DIR)
    logger = get_logger("lifespan")

    # Record Application Startup Timestamp
    app.state.start_time = datetime.now(timezone.utc)

    # Automatically create storage directories (empty folders only)
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    settings.vector_store_path.mkdir(parents=True, exist_ok=True)

    logger.info(
        f"Starting {settings.APP_NAME} v{settings.VERSION} "
        f"[Environment: {settings.ENVIRONMENT}, Debug: {settings.DEBUG}]"
    )
    logger.info(f"Upload directory initialized: {settings.upload_path.resolve()}")
    logger.info(f"Vector store directory initialized: {settings.vector_store_path.resolve()}")
    logger.info(f"CORS Allowed Origins: {settings.ALLOWED_ORIGINS}")

    yield  # Application runs and serves requests

    logger.info(f"Shutting down {settings.APP_NAME} gracefully...")


def create_application() -> FastAPI:
    """
    Application factory pattern.

    Returns:
        Configured FastAPI application instance.
    """
    settings = get_settings()

    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.VERSION,
        description="Intelligent Tender Analysis Platform API",
        debug=settings.DEBUG,
        lifespan=lifespan,
    )

    # 1. Custom Request Lifecycle Middleware (Request ID, Time Tracing, Logging)
    app.add_middleware(RequestLifecycleMiddleware)

    # 2. CORS Middleware using settings.ALLOWED_ORIGINS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 3. Global Exception Handlers
    register_exception_handlers(app)

    # 4. Mount API Routers
    app.include_router(api_router, prefix=settings.API_PREFIX)

    return app


app = create_application()
