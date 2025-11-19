"""JWT token utilities for authentication."""

from datetime import UTC, datetime, timedelta

from jose import JWTError, jwt
from sqlmodel import Session

from src.core.config import settings
from src.core.logging import logger
from src.models.user import User
from src.schemas.auth import TokenData


def create_access_token(subject: str) -> TokenData:
    """Create a JWT access token.

    Args:
        subject: The subject identifier (user_id or session_id as string)

    Returns:
        TokenData: Token data including access_token and expires_at
    """
    expires_delta = timedelta(days=settings.jwt_access_token_expire_days)
    expires_at = datetime.now(UTC) + expires_delta

    to_encode = {
        "sub": subject,
        "exp": expires_at,
        "iat": datetime.now(UTC),
    }

    encoded_jwt = jwt.encode(
        to_encode,
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )

    logger.debug(
        "access_token_created",
        subject=subject,
        expires_at=expires_at.isoformat(),
    )

    return TokenData(access_token=encoded_jwt, expires_at=expires_at)


def verify_token(token: str) -> str | None:
    """Verify and decode a JWT token.

    Args:
        token: The JWT token string

    Returns:
        Optional[str]: The subject (user_id or session_id) if valid, None otherwise
    """
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key.get_secret_value(),
            algorithms=[settings.jwt_algorithm],
        )
        subject: str | None = payload.get("sub")

        if subject is None:
            logger.warning("token_missing_subject", token_part=token[:10] + "...")
            return None

        return subject
    except JWTError as e:
        logger.error(
            "token_verification_failed",
            error=str(e),
            token_part=token[:10] + "..." if token else "empty",
        )
        return None


async def get_current_user_from_token(token: str, session: Session) -> User | None:
    """Get current user from JWT token.

    Args:
        token: The JWT token string
        session: Database session for querying user

    Returns:
        Optional[User]: The user if token is valid and user exists, None otherwise
    """
    # Verify token and get user_id
    user_id_str = verify_token(token)
    if not user_id_str:
        return None

    try:
        user_id = int(user_id_str)
    except ValueError:
        logger.warning("invalid_user_id_in_token", user_id_str=user_id_str)
        return None

    # Fetch user from database
    from src.infrastructure.repositories.user_repository import UserRepository

    user_repo = UserRepository(session)
    user = await user_repo.find_by_id(user_id)

    if not user:
        logger.warning("user_not_found_from_token", user_id=user_id)
        return None

    if not user.is_active:
        logger.warning("inactive_user_from_token", user_id=user_id)
        return None

    return user
