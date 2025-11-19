"""API key authentication utilities."""


from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader

from src.consts.http import HTTPStatus
from src.infrastructure.database import get_session
from src.infrastructure.repositories.api_key_repository import APIKeyRepository
from src.models.api_key import APIKey  # Fixed import

# Define API key header security scheme
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def verify_api_key(
    api_key: str | None = Security(api_key_header),
) -> APIKey | None:
    """Verify API key from request header.

    Args:
        api_key: API key from X-API-Key header

    Returns:
        APIKey instance if valid, None if not provided

    Raises:
        HTTPException: If API key is invalid or expired

    Example:
        @app.get("/protected")
        async def protected_route(api_key: APIKey = Depends(verify_api_key)):
            return {"user_id": api_key.user_id}
    """
    if not api_key:
        return None

    # Verify the API key
    async for session in get_session():
        repository = APIKeyRepository(session)
        key_record = await repository.verify_key(api_key)

        if not key_record:
            raise HTTPException(
                status_code=HTTPStatus.UNAUTHORIZED,
                detail="Invalid or expired API key",
            )

        return key_record


async def require_api_key(
    api_key: str | None = Security(api_key_header),
) -> APIKey:
    """Require a valid API key (raises exception if not provided or invalid).

    Args:
        api_key: API key from X-API-Key header

    Returns:
        APIKey instance

    Raises:
        HTTPException: If API key is missing, invalid, or expired

    Example:
        @app.get("/api-key-only")
        async def api_key_route(api_key: APIKey = Depends(require_api_key)):
            return {"user_id": api_key.user_id}
    """
    if not api_key:
        raise HTTPException(
            status_code=HTTPStatus.UNAUTHORIZED,
            detail="API key required",
        )

    async for session in get_session():
        repository = APIKeyRepository(session)
        key_record = await repository.verify_key(api_key)

        if not key_record:
            raise HTTPException(
                status_code=HTTPStatus.UNAUTHORIZED,
                detail="Invalid or expired API key",
            )

        return key_record


def check_api_key_permission(api_key: APIKey, required_permission: str) -> bool:
    """Check if an API key has a specific permission.

    Args:
        api_key: APIKey instance
        required_permission: Permission to check (e.g., "read:agents")

    Returns:
        True if permission granted, False otherwise

    Example:
        if not check_api_key_permission(api_key, "write:tasks"):
            raise HTTPException(status_code=403, detail="Insufficient permissions")
    """
    if not api_key.permissions:
        return False

    try:
        import json

        permissions = json.loads(api_key.permissions)
        return required_permission in permissions
    except Exception:
        return False


async def get_user_id_from_auth(
    api_key: APIKey | None = Security(verify_api_key),
) -> int | None:
    """Get user ID from either JWT token or API key.

    This function can be used in endpoints that accept both JWT and API key auth.

    Args:
        api_key: Optional API key from header

    Returns:
        User ID if authenticated, None otherwise

    Example:
        @app.get("/flexible-auth")
        async def route(
            user_id: Optional[int] = Depends(get_user_id_from_auth),
            current_user: Optional[User] = Depends(get_current_user_optional),
        ):
            # Try JWT first, fallback to API key
            uid = current_user.id if current_user else user_id
            return {"user_id": uid}
    """
    if api_key:
        return api_key.user_id
    return None
