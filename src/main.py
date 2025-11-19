"""FastAPI application factory and main entry point."""

import asyncio
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from sqlalchemy.exc import SQLAlchemyError

from src.core.config import get_settings
from src.core.limiter import limiter
from src.core.logging import get_logger
from src.core.metrics import setup_metrics  # Legacy Prometheus metrics
from src.core.middleware import MetricsMiddleware
from src.core.otel import setup_otel  # OpenTelemetry
from src.core.security_middleware import SecurityHeadersMiddleware
from src.errors.base import (
    AgentNotFoundError,
    BaseApplicationError,
    InvalidCredentialsError,
    TaskNotFoundError,
    UserNotFoundError,
)

# Initialize logger
logger = get_logger(__name__)


async def update_metrics_task():
    """Background task to periodically update database metrics."""
    from src.infrastructure.database import DatabaseManager

    while True:
        try:
            DatabaseManager.update_connection_metrics()
            await asyncio.sleep(5)  # Update every 5 seconds
        except Exception as e:
            logger.error("metrics_update_failed", error=str(e))
            await asyncio.sleep(5)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager."""
    from src.infrastructure.database import DatabaseManager

    settings = get_settings()
    logger.info("starting_application", environment=settings.environment)

    # Start background metrics task
    metrics_task = asyncio.create_task(update_metrics_task())

    # Note: Database tables are managed by Alembic migrations
    # Run 'alembic upgrade head' to create/update tables

    yield

    # Shutdown: Cancel background task
    metrics_task.cancel()
    try:
        await metrics_task
    except asyncio.CancelledError:
        pass

    # Close database connections
    try:
        await DatabaseManager.close()
        logger.info("database_connections_closed")
    except Exception as e:
        logger.error("database_close_failed", error=str(e), exc_info=True)

    logger.info("shutting_down_application")


def create_app() -> FastAPI:
    """Create and configure FastAPI application."""
    settings = get_settings()

    # Logging is already configured on module import in core.logging
    # No need to call configure_logging() here

    # Create FastAPI app
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        debug=settings.debug,
        lifespan=lifespan,
        docs_url="/docs",  # Swagger UI
        redoc_url="/redoc",  # ReDoc UI
    )

    # Set up Prometheus metrics (for backward compatibility)
    setup_metrics(app)

    # Set up OpenTelemetry instrumentation (unified observability)
    # setup_otel(app)

    # Add Request ID middleware
    @app.middleware("http")
    async def add_request_id_middleware(request: Request, call_next):
        """Add unique request ID to each request for tracking."""
        import uuid

        # Get request ID from header or generate new one
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        request.state.request_id = request_id

        # Process request
        response = await call_next(request)

        # Add request ID to response headers
        response.headers["X-Request-ID"] = request_id

        return response

    # Add custom metrics middleware
    app.add_middleware(MetricsMiddleware)

    # Add security headers middleware
    app.add_middleware(SecurityHeadersMiddleware)

    # Set up rate limiter
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    # Configure CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Custom Exception Handlers

    @app.exception_handler(BaseApplicationError)
    async def base_app_error_handler(request: Request, exc: BaseApplicationError):
        """Handle all custom application errors."""
        # Map error category to HTTP status code
        status_code_map = {
            "domain": 422,
            "validation": 400,
            "security": 401,
            "infrastructure": 503,
            "external": 502,
        }
        status_code = status_code_map.get(exc.category.value, 500)

        # Override for specific security errors
        if isinstance(exc, InvalidCredentialsError):
            status_code = 401
        elif isinstance(
            exc, (AgentNotFoundError, TaskNotFoundError, UserNotFoundError)
        ):
            status_code = 404

        logger.error(
            "application_error",
            request_id=getattr(request.state, "request_id", None),
            error_code=exc.error_code,
            message=exc.message,
            category=exc.category.value,
            details=exc.details,
        )

        return JSONResponse(
            status_code=status_code,
            content={
                "error": exc.error_code,
                "message": exc.message,
                "category": exc.category.value,
                "details": exc.details,
                "request_id": getattr(request.state, "request_id", None),
            },
        )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        """Handle FastAPI HTTP exceptions."""
        logger.warning(
            "http_exception",
            request_id=getattr(request.state, "request_id", None),
            status_code=exc.status_code,
            detail=exc.detail,
        )
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": "http_error",
                "message": exc.detail,
                "request_id": getattr(request.state, "request_id", None),
            },
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ):
        """Handle Pydantic validation errors."""
        logger.warning(
            "validation_error",
            request_id=getattr(request.state, "request_id", None),
            errors=exc.errors(),
        )
        return JSONResponse(
            status_code=422,
            content={
                "error": "validation_error",
                "message": "Request validation failed",
                "details": exc.errors(),
                "request_id": getattr(request.state, "request_id", None),
            },
        )

    @app.exception_handler(SQLAlchemyError)
    async def database_exception_handler(request: Request, exc: SQLAlchemyError):
        """Handle database errors."""
        logger.error(
            "database_error",
            request_id=getattr(request.state, "request_id", None),
            error=str(exc),
            error_type=type(exc).__name__,
        )
        return JSONResponse(
            status_code=500,
            content={
                "error": "database_error",
                "message": "A database error occurred",
                "request_id": getattr(request.state, "request_id", None),
            },
        )

    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        """Handle all unhandled exceptions."""
        logger.error(
            "unhandled_exception",
            request_id=getattr(request.state, "request_id", None),
            error=str(exc),
            error_type=type(exc).__name__,
            exc_info=True,
        )
        return JSONResponse(
            status_code=500,
            content={
                "error": "internal_server_error",
                "message": "An unexpected error occurred",
                "request_id": getattr(request.state, "request_id", None),
            },
        )

    # Root endpoint
    @app.get("/")
    @limiter.limit("100 per minute")
    async def root(request: Request):
        return {
            "message": "AI Agents Service",
            "version": settings.app_version,
            "environment": settings.environment.value,
            "docs": "/docs",
            "redoc": "/redoc",
            "api": settings.api_prefix,
        }

    # Register API routers
    from src.api.v1 import api_router
    from src.api.v1.endpoints.honeypot import honeypot_router

    app.include_router(api_router, prefix=settings.api_prefix)

    # Include honeypot routes at root level (not under /api prefix)
    app.include_router(honeypot_router)

    logger.info("application_created", environment=settings.environment)
    return app


# Create app instance
app = create_app()


if __name__ == "__main__":
    import uvicorn

    settings = get_settings()
    uvicorn.run(
        "src.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )
