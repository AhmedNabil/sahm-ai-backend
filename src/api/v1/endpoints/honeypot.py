"""Honeypot endpoints for detecting and logging malicious activity."""

from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, Response

from src.core.logging import get_logger
from src.infrastructure.database import get_session
from src.infrastructure.repositories.audit_repository import AuditLogRepository

logger = get_logger(__name__)

# Create honeypot router
honeypot_router = APIRouter(tags=["honeypot"], include_in_schema=False)


async def log_honeypot_access(
    request: Request,
    endpoint: str,
    details: dict[str, Any] | None = None,
):
    """Log honeypot endpoint access.

    Args:
        request: FastAPI request
        endpoint: Honeypot endpoint that was accessed
        details: Additional details to log
    """
    ip_address = request.client.host if request.client else "unknown"
    user_agent = request.headers.get("user-agent", "unknown")

    # Log with structured logging
    logger.warning(
        "honeypot_access_detected",
        endpoint=endpoint,
        ip_address=ip_address,
        user_agent=user_agent,
        method=request.method,
        headers=dict(request.headers),
        details=details,
    )

    # Save to audit log
    async for session in get_session():
        repository = AuditLogRepository(session)
        await repository.create_log(
            action="honeypot_access",
            resource_type="security",
            resource_id=endpoint,
            status="failure",
            ip_address=ip_address,
            user_agent=user_agent,
            details=details,
        )
        break


# Admin panel honeypots (common attack targets)
@honeypot_router.get("/admin")
@honeypot_router.post("/admin")
async def admin_root(request: Request):
    """Fake admin panel root."""
    await log_honeypot_access(request, "/admin")
    return Response(status_code=404)


@honeypot_router.get("/admin/")
@honeypot_router.post("/admin/")
async def admin_root_slash(request: Request):
    """Fake admin panel root with trailing slash."""
    await log_honeypot_access(request, "/admin/")
    return Response(status_code=404)


@honeypot_router.get("/admin/login")
@honeypot_router.post("/admin/login")
async def admin_login(request: Request):
    """Fake admin login page."""
    await log_honeypot_access(request, "/admin/login")
    return JSONResponse(
        status_code=401,
        content={"error": "Unauthorized"},
    )


@honeypot_router.get("/admin/users")
@honeypot_router.post("/admin/users")
@honeypot_router.get("/admin/dashboard")
async def admin_pages(request: Request):
    """Fake admin pages."""
    await log_honeypot_access(request, request.url.path)
    return Response(status_code=404)


# Database admin panels
@honeypot_router.get("/phpmyadmin")
@honeypot_router.post("/phpmyadmin")
@honeypot_router.get("/phpMyAdmin")
@honeypot_router.post("/phpMyAdmin")
@honeypot_router.get("/pma")
@honeypot_router.post("/pma")
async def phpmyadmin(request: Request):
    """Fake phpMyAdmin endpoint."""
    await log_honeypot_access(request, request.url.path, {"tool": "phpmyadmin"})
    return Response(status_code=404)


@honeypot_router.get("/adminer")
@honeypot_router.post("/adminer")
@honeypot_router.get("/adminer.php")
@honeypot_router.post("/adminer.php")
async def adminer(request: Request):
    """Fake Adminer endpoint."""
    await log_honeypot_access(request, request.url.path, {"tool": "adminer"})
    return Response(status_code=404)


# Configuration file honeypots
@honeypot_router.get("/.env")
@honeypot_router.get("/.env.local")
@honeypot_router.get("/.env.production")
@honeypot_router.get("/.env.development")
async def env_files(request: Request):
    """Fake .env file endpoints."""
    await log_honeypot_access(
        request,
        request.url.path,
        {"type": "config_file", "severity": "high"},
    )
    return Response(status_code=404)


@honeypot_router.get("/config.json")
@honeypot_router.get("/config.yaml")
@honeypot_router.get("/config.yml")
@honeypot_router.get("/settings.json")
async def config_files(request: Request):
    """Fake configuration file endpoints."""
    await log_honeypot_access(request, request.url.path, {"type": "config_file"})
    return Response(status_code=404)


# WordPress honeypots (common CMS attacks)
@honeypot_router.get("/wp-admin")
@honeypot_router.post("/wp-admin")
@honeypot_router.get("/wp-login.php")
@honeypot_router.post("/wp-login.php")
@honeypot_router.get("/wp-content")
@honeypot_router.get("/wp-includes")
async def wordpress(request: Request):
    """Fake WordPress endpoints."""
    await log_honeypot_access(request, request.url.path, {"cms": "wordpress"})
    return Response(status_code=404)


# Database backup honeypots
@honeypot_router.get("/backup.sql")
@honeypot_router.get("/backup.zip")
@honeypot_router.get("/db.sql")
@honeypot_router.get("/database.sql")
@honeypot_router.get("/dump.sql")
async def backup_files(request: Request):
    """Fake database backup endpoints."""
    await log_honeypot_access(
        request,
        request.url.path,
        {"type": "backup_file", "severity": "high"},
    )
    return Response(status_code=404)


# Git repository honeypots
@honeypot_router.get("/.git")
@honeypot_router.get("/.git/config")
@honeypot_router.get("/.git/HEAD")
async def git_files(request: Request):
    """Fake .git repository endpoints."""
    await log_honeypot_access(
        request,
        request.url.path,
        {"type": "git_repo", "severity": "critical"},
    )
    return Response(status_code=404)


# API key / credentials honeypots
@honeypot_router.get("/api/keys")
@honeypot_router.get("/api/credentials")
@honeypot_router.get("/api/secrets")
@honeypot_router.get("/keys.json")
@honeypot_router.get("/credentials.json")
async def credential_endpoints(request: Request):
    """Fake credential endpoints."""
    await log_honeypot_access(
        request,
        request.url.path,
        {"type": "credentials", "severity": "critical"},
    )
    return Response(status_code=404)


# Server info honeypots
@honeypot_router.get("/server-status")
@honeypot_router.get("/server-info")
@honeypot_router.get("/status")
@honeypot_router.get("/phpinfo.php")
@honeypot_router.get("/info.php")
async def server_info(request: Request):
    """Fake server information endpoints."""
    await log_honeypot_access(request, request.url.path, {"type": "server_info"})
    return Response(status_code=404)


# Shell / Remote execution honeypots
@honeypot_router.get("/shell")
@honeypot_router.post("/shell")
@honeypot_router.get("/cmd")
@honeypot_router.post("/cmd")
@honeypot_router.get("/console")
@honeypot_router.post("/console")
async def shell_endpoints(request: Request):
    """Fake shell/remote execution endpoints."""
    await log_honeypot_access(
        request,
        request.url.path,
        {"type": "remote_execution", "severity": "critical"},
    )
    return Response(status_code=404)


# Common vulnerability paths
@honeypot_router.get("/cgi-bin")
@honeypot_router.post("/cgi-bin")
@honeypot_router.get("/.htaccess")
@honeypot_router.get("/web.config")
async def vulnerability_paths(request: Request):
    """Fake common vulnerability paths."""
    await log_honeypot_access(request, request.url.path, {"type": "vulnerability"})
    return Response(status_code=404)


# Trap with slightly misspelled legitimate endpoints
@honeypot_router.get("/api/v1/login")  # Note: real is /auth/login
@honeypot_router.post("/api/v1/login")
@honeypot_router.get("/api/admin")
@honeypot_router.post("/api/admin")
async def fake_api_endpoints(request: Request):
    """Fake API endpoints that look legitimate."""
    await log_honeypot_access(
        request,
        request.url.path,
        {"type": "fake_api", "note": "similar_to_real_endpoint"},
    )
    return JSONResponse(
        status_code=401,
        content={"error": "Unauthorized"},
    )
