"""Session management endpoints."""

import uuid

from fastapi import APIRouter, Depends, Form, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

# Import get_current_user from auth endpoints
from src.api.v1.endpoints.auth import get_current_user
from src.core.logging import logger
from src.infrastructure import SessionRepository, get_session
from src.models.session import Session
from src.models.user import User
from src.schemas.auth import SessionResponse
from src.utils.auth import create_access_token, verify_token
from src.utils.sanitization import sanitize_string

router = APIRouter(prefix="/sessions", tags=["sessions"])
security = HTTPBearer()


async def get_current_session(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db_session: AsyncSession = Depends(get_session),
) -> Session:
    """Dependency to get the current session from token.

    Args:
        credentials: JWT token from Authorization header
        db_session: Database session

    Returns:
        Session: The authenticated session

    Raises:
        HTTPException: If token is invalid or session not found
    """
    try:
        # Sanitize and verify token
        token = sanitize_string(credentials.credentials)
        session_id = verify_token(token)

        if session_id is None:
            logger.error("invalid_session_token", token_part=token[:10] + "...")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid session credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )

        # Get session from database
        session_repo = SessionRepository(db_session)
        chat_session = await session_repo.find_by_id(session_id)

        if chat_session is None:
            logger.error("session_not_found", session_id=session_id)
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found",
                headers={"WWW-Authenticate": "Bearer"},
            )

        return chat_session

    except ValueError as ve:
        logger.error("session_token_validation_failed", error=str(ve), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid token format",
            headers={"WWW-Authenticate": "Bearer"},
        )


@router.post(
    "/guest", response_model=SessionResponse, status_code=status.HTTP_201_CREATED
)
async def create_guest_session(
    db_session: AsyncSession = Depends(get_session),
):
    """Create a new guest (anonymous) session.

    Guest sessions are not associated with a user account.

    Args:
        db_session: Database session

    Returns:
        SessionResponse: Created session with access token
    """
    try:
        # Generate unique session ID
        session_id = str(uuid.uuid4())

        # Create session in database (no user_id for guest)
        session_repo = SessionRepository(db_session)
        chat_session = await session_repo.create(
            session_id=session_id,
            user_id=None,
            name="Guest Conversation",
        )

        # Create access token for the session
        token_data = create_access_token(session_id)

        logger.info(
            "guest_session_created",
            session_id=session_id,
            expires_at=token_data.expires_at.isoformat(),
        )

        return SessionResponse(
            session_id=session_id,
            name=chat_session.name,
            token=token_data,
        )

    except Exception as e:
        logger.error("guest_session_creation_failed", error=str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create session",
        )


@router.post("/", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
async def create_user_session(
    user: User = Depends(get_current_user),
    db_session: AsyncSession = Depends(get_session),
):
    """Create a new session for the authenticated user.

    Args:
        user: Current authenticated user
        db_session: Database session

    Returns:
        SessionResponse: Created session information
    """
    try:
        # Generate unique session ID
        session_id = str(uuid.uuid4())

        # Create session in database
        session_repo = SessionRepository(db_session)
        chat_session = await session_repo.create(
            session_id=session_id,
            user_id=user.id,
            name="New Conversation",
        )

        await db_session.commit()

        logger.info(
            "user_session_created",
            session_id=session_id,
            user_id=user.id,
        )

        return SessionResponse(
            session_id=session_id,
            name=chat_session.name,
            token=None,  # User sessions don't need separate token
        )

    except Exception as e:
        logger.error(
            "user_session_creation_failed",
            user_id=user.id,
            error=str(e),
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create session",
        )


@router.get("/", response_model=list[SessionResponse])
async def list_user_sessions(
    user: User = Depends(get_current_user),
    db_session: AsyncSession = Depends(get_session),
):
    """Get all sessions for the authenticated user.

    Args:
        user: Current authenticated user
        db_session: Database session

    Returns:
        List[SessionResponse]: List of user's sessions
    """
    try:
        session_repo = SessionRepository(db_session)
        sessions = await session_repo.find_by_user_id(user.id)

        return [
            SessionResponse(
                session_id=session.id,
                name=session.name,
                token=None,
            )
            for session in sessions
        ]

    except Exception as e:
        logger.error(
            "list_sessions_failed",
            user_id=user.id,
            error=str(e),
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve sessions",
        )


@router.patch("/{session_id}/name", response_model=SessionResponse)
async def update_session_name(
    session_id: str,
    name: str = Form(..., description="New session name"),
    current_session: Session = Depends(get_current_session),
    db_session: AsyncSession = Depends(get_session),
):
    """Update a session's name.

    Args:
        session_id: Session ID to update
        name: New name for the session
        current_session: Current authenticated session
        db_session: Database session

    Returns:
        SessionResponse: Updated session information

    Raises:
        HTTPException: If session ID doesn't match authenticated session
    """
    try:
        # Sanitize inputs
        sanitized_session_id = sanitize_string(session_id)
        sanitized_name = sanitize_string(name)

        # Verify the session ID matches the authenticated session
        if sanitized_session_id != current_session.id:
            logger.warning(
                "session_id_mismatch",
                requested_id=sanitized_session_id,
                authenticated_id=current_session.id,
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot modify other sessions",
            )

        # Update session name
        session_repo = SessionRepository(db_session)
        updated_session = await session_repo.update_name(
            sanitized_session_id,
            sanitized_name,
        )

        if updated_session is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found",
            )

        await db_session.commit()

        return SessionResponse(
            session_id=updated_session.id,
            name=updated_session.name,
            token=None,
        )

    except ValueError as ve:
        logger.error(
            "session_update_validation_failed",
            error=str(ve),
            session_id=session_id,
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(ve),
        )


@router.delete("/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_session(
    session_id: str,
    current_session: Session = Depends(get_current_session),
    db_session: AsyncSession = Depends(get_session),
):
    """Delete a session.

    Args:
        session_id: Session ID to delete
        current_session: Current authenticated session
        db_session: Database session

    Raises:
        HTTPException: If session ID doesn't match authenticated session
    """
    try:
        # Sanitize input
        sanitized_session_id = sanitize_string(session_id)

        # Verify the session ID matches the authenticated session
        if sanitized_session_id != current_session.id:
            logger.warning(
                "session_delete_unauthorized",
                requested_id=sanitized_session_id,
                authenticated_id=current_session.id,
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot delete other sessions",
            )

        # Delete session
        session_repo = SessionRepository(db_session)
        deleted = await session_repo.delete(sanitized_session_id)

        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found",
            )

        await db_session.commit()

        logger.info("session_deleted", session_id=sanitized_session_id)

    except ValueError as ve:
        logger.error(
            "session_deletion_validation_failed",
            error=str(ve),
            session_id=session_id,
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(ve),
        )
