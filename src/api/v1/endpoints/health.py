"""Health check endpoints.

This module provides health check and status endpoints for monitoring
application health and readiness.
"""

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Request

from src.consts.http import HTTPStatus
from src.core.config import settings
from src.core.limiter import limiter
from src.core.logging import get_logger

logger = get_logger(__name__)

router = APIRouter()


@router.get(
    "/health",
    response_model=dict[str, Any],
    status_code=HTTPStatus.OK,
    summary="Health Check",
    description="Check if the service is healthy and operational",
)
@limiter.limit("100 per minute")
async def health_check(request: Request) -> dict[str, Any]:
    """Check application health status.

    Returns:
        dict: Health status information including service name, version, and status

    Example Response:
        ```json
        {
            "status": "healthy",
            "service": "AI Agents Service",
            "version": "0.1.0",
            "timestamp": "2025-11-06T12:00:00.000Z",
            "environment": "development"
        }
        ```
    """
    logger.info("health_check_called", environment=settings.environment.value)

    return {
        "status": "healthy",
        "service": settings.app_name,
        "version": settings.app_version,
        "timestamp": datetime.utcnow().isoformat(),
        "environment": settings.environment.value,
    }


@router.get(
    "/readiness",
    response_model=dict[str, Any],
    status_code=HTTPStatus.OK,
    summary="Readiness Check",
    description="Check if the service is ready to accept requests",
)
@limiter.limit("100 per minute")
async def readiness_check(request: Request) -> dict[str, Any]:
    """Check if application is ready to serve requests.

    This endpoint can be used for Kubernetes readiness probes.

    Returns:
        dict: Readiness status information

    Example Response:
        ```json
        {
            "ready": true,
            "checks": {
                "database": "ok",
                "cache": "ok"
            }
        }
        ```
    """
    logger.debug("readiness_check_called")

    # Perform actual health checks
    checks = {}

    # Database health check
    try:
        from src.infrastructure.database import DatabaseManager

        db_manager = DatabaseManager()
        async with db_manager.get_session() as session:
            # Execute simple query to verify connection
            from sqlalchemy import text

            await session.execute(text("SELECT 1"))
            checks["database"] = "ok"
            logger.debug("database_health_check_passed")
    except Exception as e:
        checks["database"] = "degraded"
        logger.error("database_health_check_failed", error=str(e))

    # Cache health check (placeholder for future Redis integration)
    checks["cache"] = "ok"  # Will be "n/a" until Redis is added

    is_ready = all(status == "ok" for status in checks.values())

    return {
        "ready": is_ready,
        "checks": checks,
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get(
    "/liveness",
    response_model=dict[str, Any],
    status_code=HTTPStatus.OK,
    summary="Liveness Check",
    description="Check if the service is alive",
)
async def liveness_check() -> dict[str, Any]:
    """Check if application is alive.

    This endpoint can be used for Kubernetes liveness probes.
    Simple check that always returns OK if the service is running.

    Returns:
        dict: Liveness status

    Example Response:
        ```json
        {
            "alive": true
        }
        ```
    """
    return {
        "alive": True,
        "timestamp": datetime.utcnow().isoformat(),
    }
