"""Dual authentication - accept either JWT or API Key."""


from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlmodel import Session

from src.consts.http import HTTPStatus
from src.core.logging import logger
from src.infrastructure.database import get_session
from src.infrastructure.repositories.api_key_repository import APIKeyRepository
from src.models.api_key import APIKey
from src.models.user import User
from src.utils.auth import get_current_user_from_token

security = HTTPBearer(auto_error=False)


async def get_current_user_or_api_key(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    session: Session = Depends(get_session),
) -> User | APIKey:
    """Get current user from either JWT token or API key.

    Priority:
    1. Try JWT token from Authorization header
    2. Try API key from X-API-Key header
    3. Raise 401 if neither is present or valid

    Args:
        request: FastAPI request
        credentials: Optional Bearer token credentials
        session: Database session

    Returns:
        Either User instance (from JWT) or APIKey instance (from API key)

    Raises:
        HTTPException: 401 if no valid authentication found

    Example:
        @app.get("/protected")
        async def protected_route(
            auth: Union[User, APIKey] = Depends(get_current_user_or_api_key)
        ):
            if isinstance(auth, User):
                return {"type": "jwt", "user_id": auth.id}
            else:
                return {"type": "api_key", "user_id": auth.user_id}
    """
    # Try JWT token first
    if credentials:
        try:
            user = await get_current_user_from_token(credentials.credentials, session)
            if user:
                # Store in request state for logging/audit
                request.state.user_id = user.id
                request.state.auth_type = "jwt"
                logger.debug("authenticated_with_jwt", user_id=user.id)
                return user
        except Exception as e:
            logger.debug("jwt_auth_failed", error=str(e))
            pass  # Fall through to try API key

    # Try API key
    api_key_header = request.headers.get("X-API-Key")
    logger.debug(
        "checking_api_key",
        has_header=bool(api_key_header),
        header_value=api_key_header[:20] if api_key_header else None,
    )
    if api_key_header:
        try:
            # Verify the API key directly using repository
            api_key_repo = APIKeyRepository(session)
            api_key = await api_key_repo.verify_key(api_key_header)
            logger.debug(
                "api_key_verification_result",
                valid=bool(api_key),
                api_key_obj=str(api_key),
            )
            if api_key:
                # Store in request state for logging/audit
                request.state.user_id = api_key.user_id
                request.state.auth_type = "api_key"
                logger.debug("authenticated_with_api_key", user_id=api_key.user_id)
                return api_key
        except Exception as e:
            logger.error(
                "api_key_auth_exception", error=str(e), error_type=type(e).__name__
            )
            pass  # Fall through to raise 401

    # Neither authentication method worked
    logger.warning(
        "authentication_failed",
        has_jwt=bool(credentials),
        has_api_key=bool(api_key_header),
    )
    raise HTTPException(
        status_code=HTTPStatus.UNAUTHORIZED,
        detail="Authentication required. Provide either JWT token or API key.",
        headers={"WWW-Authenticate": 'Bearer, API-Key realm="X-API-Key"'},
    )


async def get_user_id_from_auth(
    auth: User | APIKey = Depends(get_current_user_or_api_key),
) -> int:
    """Extract user ID from either User or APIKey.

    Helper dependency that returns just the user ID.

    Args:
        auth: Either User or APIKey instance

    Returns:
        User ID as integer
    """
    if isinstance(auth, User):
        return auth.id
    else:
        return auth.user_id
