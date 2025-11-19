"""Rate limiting configuration for the application.

This module configures rate limiting using slowapi, with per-user limits
for authenticated users and IP-based limits for anonymous users.
"""

from fastapi import Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from src.core.config import settings


def get_user_id_or_ip(request: Request) -> str:
    """Get user ID for authenticated requests, IP for anonymous.

    This function is used as the key_func for rate limiting, allowing
    us to apply per-user limits for authenticated users and IP-based
    limits for anonymous users.

    Args:
        request: FastAPI request object

    Returns:
        User identifier string (user:ID or ip:ADDRESS)
    """
    # Check if user is authenticated (added by auth middleware)
    user = getattr(request.state, "user", None)
    if user:
        user_id = getattr(user, "id", None)
        if user_id:
            return f"user:{user_id}"

    # Fallback to IP address for anonymous users
    return f"ip:{get_remote_address(request)}"


# Initialize rate limiter with per-user/per-IP limiting
limiter = Limiter(
    key_func=get_user_id_or_ip,
    default_limits=settings.rate_limit_default,
    enabled=settings.rate_limit_enabled,
)
