"""Audit logging utilities and decorators."""

from collections.abc import Callable
from functools import wraps
from typing import Any

from fastapi import Request

from src.infrastructure.database import get_session
from src.infrastructure.repositories.audit_repository import AuditLogRepository


async def log_audit(
    request: Request,
    action: str,
    resource_type: str,
    status: str,
    user_id: int | None = None,
    resource_id: str | None = None,
    details: dict[str, Any] | None = None,
    error_message: str | None = None,
) -> None:
    """Log an audit event.

    Args:
        request: FastAPI request object
        action: Type of action performed
        resource_type: Type of resource affected
        status: Status of the action (success, failure, error)
        user_id: Optional user ID
        resource_id: Optional resource ID
        details: Optional additional details as dict
        error_message: Optional error message
    """
    # Extract IP address
    ip_address = request.client.host if request.client else "unknown"

    # Extract user agent
    user_agent = request.headers.get("user-agent")

    # Create audit log
    async for session in get_session():
        repository = AuditLogRepository(session)
        await repository.create_log(
            action=action,
            resource_type=resource_type,
            status=status,
            ip_address=ip_address,
            user_id=user_id,
            resource_id=resource_id,
            user_agent=user_agent,
            details=details,
            error_message=error_message,
        )


def audit_action(
    action: str,
    resource_type: str,
    get_resource_id: Callable | None = None,
):
    """Decorator to automatically log audit events for endpoint functions.

    Args:
        action: Type of action being performed
        resource_type: Type of resource being affected
        get_resource_id: Optional function to extract resource ID from response

    Example:
        @audit_action("create_agent", "agent", lambda result: result.get("id"))
        async def create_agent(request: Request, data: AgentCreate):
            # ... endpoint logic
            return {"id": "agent-123", "name": "My Agent"}
    """

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Find request object in arguments
            request: Request | None = None
            for arg in args:
                if isinstance(arg, Request):
                    request = arg
                    break

            if not request:
                # Try to find in kwargs
                request = kwargs.get("request")

            if not request:
                # Cannot audit without request
                return await func(*args, **kwargs)

            # Extract user ID from request state (set by auth middleware)
            user_id = getattr(request.state, "user_id", None)

            try:
                # Execute the function
                result = await func(*args, **kwargs)

                # Extract resource ID if getter function provided
                resource_id = None
                if get_resource_id and result:
                    try:
                        if isinstance(result, dict):
                            resource_id = get_resource_id(result)
                        else:
                            resource_id = get_resource_id(result.__dict__)
                    except Exception:
                        pass  # Failed to extract resource ID

                # Log success
                await log_audit(
                    request=request,
                    action=action,
                    resource_type=resource_type,
                    status="success",
                    user_id=user_id,
                    resource_id=str(resource_id) if resource_id else None,
                    details={"args": str(args), "kwargs": str(kwargs)},
                )

                return result

            except Exception as e:
                # Log failure
                await log_audit(
                    request=request,
                    action=action,
                    resource_type=resource_type,
                    status="error",
                    user_id=user_id,
                    error_message=str(e),
                    details={"args": str(args), "kwargs": str(kwargs)},
                )
                # Re-raise the exception
                raise

        return wrapper

    return decorator


def audit_login_attempt(success: bool):
    """Decorator specifically for login attempts.

    Args:
        success: Whether to log success or failure

    Example:
        @audit_login_attempt(success=True)
        async def login(request: Request, credentials: LoginRequest):
            # ... login logic
    """

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            request: Request | None = None
            for arg in args:
                if isinstance(arg, Request):
                    request = arg
                    break

            if not request:
                request = kwargs.get("request")

            if not request:
                return await func(*args, **kwargs)

            try:
                result = await func(*args, **kwargs)

                # Extract user ID from result if available
                user_id = None
                if isinstance(result, dict):
                    user_id = result.get("user_id")

                await log_audit(
                    request=request,
                    action="login",
                    resource_type="user",
                    status="success" if success else "failure",
                    user_id=user_id,
                    details={
                        "email": kwargs.get("credentials", {}).get("email", "unknown")
                    },
                )

                return result

            except Exception as e:
                await log_audit(
                    request=request,
                    action="login",
                    resource_type="user",
                    status="error",
                    error_message=str(e),
                )
                raise

        return wrapper

    return decorator
