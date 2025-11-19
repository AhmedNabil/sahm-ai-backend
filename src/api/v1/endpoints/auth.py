"""Authentication endpoints - register and login."""

from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, Form, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import Session

from src.core.limiter import limiter
from src.core.logging import logger
from src.infrastructure import UserRepository, get_session
from src.models.api_key import APIKey  # Fixed import
from src.models.user import User
from src.schemas.auth import TokenResponse, UserCreate, UserResponse
from src.utils.auth import create_access_token, verify_token
from src.utils.sanitization import (
    sanitize_email,
    sanitize_string,
    validate_password_strength,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])
security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db_session: AsyncSession = Depends(get_session),
) -> User:
    """Dependency to get the current authenticated user.

    Args:
        credentials: JWT token from Authorization header
        session: Database session

    Returns:
        User: The authenticated user

    Raises:
        HTTPException: If token is invalid or user not found
    """
    try:
        # Sanitize and verify token
        token = sanitize_string(credentials.credentials)
        user_id_str = verify_token(token)

        if user_id_str is None:
            logger.error("invalid_token", token_part=token[:10] + "...")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )

        # Get user from database
        user_repo = UserRepository(db_session)
        user_id = int(user_id_str)
        user = await user_repo.find_by_id(user_id)

        if user is None:
            logger.error("user_not_found", user_id=user_id)
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
                headers={"WWW-Authenticate": "Bearer"},
            )

        return user

    except ValueError as ve:
        logger.error("token_validation_failed", error=str(ve), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid token format",
            headers={"WWW-Authenticate": "Bearer"},
        )


@router.post(
    "/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED
)
@limiter.limit("10 per minute")  # Strict rate limit for registration
async def register(
    request: Request,
    user_data: UserCreate,
    session: AsyncSession = Depends(get_session),
):
    """Register a new user account.

    Args:
        request: FastAPI request (for rate limiting)
        user_data: User registration data
        session: Database session

    Returns:
        UserResponse: Created user information (without password)

    Raises:
        HTTPException: If email already exists or validation fails
    """
    try:
        user_repo = UserRepository(session)

        # Sanitize and validate email
        sanitized_email = sanitize_email(user_data.email)

        # Check if email already exists
        if await user_repo.exists_by_email(sanitized_email):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered",
            )

        # Extract and validate password
        password = user_data.password.get_secret_value()

        # Validate password strength
        validate_password_strength(password)

        # Hash password (bcrypt will handle truncation internally)
        hashed_password = User.hash_password(password)

        # Create user
        user = await user_repo.create(
            email=sanitized_email,
            hashed_password=hashed_password,
            given_name=user_data.given_name,
            family_name=user_data.family_name,
            picture=user_data.picture,
            mobile=user_data.mobile,
        )

        await session.commit()

        logger.info("user_registered", user_id=user.id, email=user.email)

        return UserResponse(
            id=user.id,
            email=user.email,
            given_name=user.given_name,
            family_name=user.family_name,
            picture=user.picture,
            mobile=user.mobile,
            is_active=user.is_active,
            created_at=user.created_at,
        )

    except ValueError as ve:
        logger.error("registration_validation_failed", error=str(ve), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(ve),
        )


@router.post("/login", response_model=TokenResponse)
@limiter.limit("10 per minute")  # Strict rate limit for login
async def login(
    request: Request,
    username: str = Form(..., description="User email address"),
    password: str = Form(..., description="User password"),
    grant_type: str = Form(default="password", description="OAuth2 grant type"),
    session: AsyncSession = Depends(get_session),
):
    """Login with email and password.

    Args:
        request: FastAPI request (for rate limiting)
        username: User email address
        password: User password
        grant_type: OAuth2 grant type (must be 'password')
        session: Database session

    Returns:
        TokenResponse: JWT access token

    Raises:
        HTTPException: If credentials are invalid
    """
    try:
        # Sanitize inputs
        username = sanitize_string(username)
        password = sanitize_string(password)
        grant_type = sanitize_string(grant_type)

        # Verify grant type
        if grant_type != "password":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unsupported grant type. Must be 'password'",
            )

        # Find user by email
        user_repo = UserRepository(session)
        user = await user_repo.find_by_email(username)

        if user is None or not user.verify_password(password):
            logger.warning("login_failed", email=username)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password",
                headers={"WWW-Authenticate": "Bearer"},
            )

        # Check if user is active
        if not user.is_active:
            logger.warning(
                "inactive_user_login_attempt", user_id=user.id, email=user.email
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is inactive",
            )

        # Create access token
        token_data = create_access_token(str(user.id))

        logger.info("user_logged_in", user_id=user.id, email=user.email)

        return TokenResponse(
            access_token=token_data.access_token,
            token_type="bearer",
            expires_at=token_data.expires_at,
        )

    except ValueError as ve:
        logger.error("login_validation_failed", error=str(ve), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(ve),
        )


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    user: User = Depends(get_current_user),
):
    """Get current authenticated user information.

    Args:
        user: Current authenticated user (from dependency)

    Returns:
        UserResponse: User information
    """
    return UserResponse(
        id=user.id,
        email=user.email,
        given_name=user.given_name,
        family_name=user.family_name,
        picture=user.picture,
        mobile=user.mobile,
        is_active=user.is_active,
        created_at=user.created_at,
    )


@router.post("/api-keys", status_code=status.HTTP_201_CREATED)
async def create_api_key(
    request: Request,
    name: str = Form(..., description="Name for this API key"),
    expires_in_days: int = Form(default=90, description="Days until expiration"),
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Create a new API key for the authenticated user.

    Args:
        request: FastAPI request
        name: Name/description for the API key
        expires_in_days: Number of days until key expires
        user: Current authenticated user
        session: Database session

    Returns:
        dict: API key details including the key itself (only shown once)
    """
    try:
        from src.infrastructure.repositories.api_key_repository import APIKeyRepository

        # Calculate expiration
        expires_at = (
            datetime.now(UTC) + timedelta(days=expires_in_days)
            if expires_in_days > 0
            else None
        )

        # Use repository to create API key
        repository = APIKeyRepository(session)
        api_key_record, full_key = await repository.create_key(
            user_id=user.id,
            name=sanitize_string(name),
            prefix="sk_live",
            expires_at=expires_at,
        )

        logger.info(
            "api_key_created", user_id=user.id, key_name=name, key_id=api_key_record.id
        )

        return {
            "id": api_key_record.id,
            "name": api_key_record.name,
            "prefix": api_key_record.prefix,
            "api_key": full_key,  # Only returned once!
            "expires_at": (
                api_key_record.expires_at.isoformat()
                if api_key_record.expires_at
                else None
            ),
            "created_at": api_key_record.created_at.isoformat(),
            "message": "Save this API key securely - it won't be shown again!",
        }

    except Exception as e:
        logger.error(
            "api_key_creation_failed", error=str(e), user_id=user.id, exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create API key",
        )


@router.get("/api-keys")
async def list_api_keys(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """List all API keys for the authenticated user (without showing the actual keys).

    Args:
        user: Current authenticated user
        session: Database session

    Returns:
        list: List of API keys (without the actual key values)
    """
    try:
        result = await session.execute(
            select(APIKey)
            .where(APIKey.user_id == user.id)
            .order_by(APIKey.created_at.desc())
        )
        api_keys = result.scalars().all()

        return [
            {
                "id": key.id,
                "name": key.name,
                "is_active": key.is_active,
                "expires_at": key.expires_at.isoformat() if key.expires_at else None,
                "last_used_at": (
                    key.last_used_at.isoformat() if key.last_used_at else None
                ),
                "created_at": key.created_at.isoformat(),
            }
            for key in api_keys
        ]

    except Exception as e:
        logger.error(
            "api_key_list_failed", error=str(e), user_id=user.id, exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list API keys",
        )


@router.delete("/api-keys/{key_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_api_key(
    key_id: int,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Revoke/delete an API key.

    Args:
        key_id: ID of the API key to revoke
        user: Current authenticated user
        session: Database session

    Raises:
        HTTPException: If key not found or doesn't belong to user
    """
    try:
        result = await session.execute(
            select(APIKey).where(APIKey.id == key_id, APIKey.user_id == user.id)
        )
        api_key = result.scalar_one_or_none()

        if not api_key:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="API key not found"
            )

        await session.delete(api_key)
        await session.commit()

        logger.info(
            "api_key_revoked", user_id=user.id, key_id=key_id, key_name=api_key.name
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "api_key_revoke_failed",
            error=str(e),
            user_id=user.id,
            key_id=key_id,
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to revoke API key",
        )
