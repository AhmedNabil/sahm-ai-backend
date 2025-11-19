"""Session repository implementation."""


from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from src.core.logging import logger
from src.models.session import Session


class SessionRepository:
    """Repository for Session entity operations.

    Handles all database operations for Session entities.
    Uses Repository pattern for clean separation of concerns.
    """

    def __init__(self, session: AsyncSession):
        """Initialize repository with database session.

        Args:
            session: Database session for operations
        """
        self.session = session

    async def create(
        self,
        session_id: str,
        user_id: int | None = None,
        name: str = "New Conversation",
    ) -> Session:
        """Create a new session.

        Args:
            session_id: Unique session ID (UUID)
            user_id: ID of the user owning the session (optional for guest)
            name: Session name/title

        Returns:
            Session: The created session
        """
        chat_session = Session(
            id=session_id,
            user_id=user_id,
            name=name,
        )

        self.session.add(chat_session)
        await self.session.flush()
        await self.session.refresh(chat_session)

        logger.info(
            "session_created", session_id=session_id, user_id=user_id, name=name
        )
        return chat_session

    async def find_by_id(self, session_id: str) -> Session | None:
        """Find a session by ID.

        Args:
            session_id: Session ID to search for

        Returns:
            Optional[Session]: The session if found, None otherwise
        """
        result = await self.session.get(Session, session_id)
        return result

    async def find_by_user_id(self, user_id: int) -> list[Session]:
        """Find all sessions belonging to a user.

        Args:
            user_id: User ID to search for

        Returns:
            List[Session]: List of sessions
        """
        statement = select(Session).where(Session.user_id == user_id)
        result = await self.session.execute(statement)
        return list(result.scalars().all())

    async def update_name(self, session_id: str, name: str) -> Session | None:
        """Update a session's name.

        Args:
            session_id: ID of the session to update
            name: New name for the session

        Returns:
            Optional[Session]: The updated session if found, None otherwise
        """
        chat_session = await self.find_by_id(session_id)
        if not chat_session:
            return None

        chat_session.name = name
        self.session.add(chat_session)
        await self.session.flush()
        await self.session.refresh(chat_session)

        logger.info("session_name_updated", session_id=session_id, name=name)
        return chat_session

    async def delete(self, session_id: str) -> bool:
        """Delete a session by ID.

        Args:
            session_id: ID of the session to delete

        Returns:
            bool: True if deleted, False if not found
        """
        chat_session = await self.find_by_id(session_id)
        if not chat_session:
            return False

        await self.session.delete(chat_session)
        logger.info("session_deleted", session_id=session_id)
        return True
