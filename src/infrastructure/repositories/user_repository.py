"""User repository implementation."""


from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from src.core.logging import logger
from src.models.user import User


class UserRepository:
    """Repository for User entity operations.

    Handles all database operations for User entities.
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
        email: str,
        hashed_password: str,
        given_name: str | None = None,
        family_name: str | None = None,
        picture: str | None = None,
        mobile: str | None = None,
    ) -> User:
        """Create a new user.

        Args:
            email: User email address
            hashed_password: Pre-hashed password
            given_name: First name (optional)
            family_name: Last name (optional)
            picture: Profile picture URL (optional)
            mobile: Mobile phone number (optional)

        Returns:
            User: The created user
        """
        user = User(
            email=email,
            hashed_password=hashed_password,
            given_name=given_name,
            family_name=family_name,
            picture=picture,
            mobile=mobile,
        )

        self.session.add(user)
        await self.session.flush()  # Get the ID without committing
        await self.session.refresh(user)

        logger.info("user_created", user_id=user.id, email=email)
        return user

    async def find_by_id(self, user_id: int) -> User | None:
        """Find a user by ID.

        Args:
            user_id: User ID to search for

        Returns:
            Optional[User]: The user if found, None otherwise
        """
        result = await self.session.get(User, user_id)
        return result

    async def find_by_email(self, email: str) -> User | None:
        """Find a user by email address.

        Args:
            email: Email address to search for

        Returns:
            Optional[User]: The user if found, None otherwise
        """
        statement = select(User).where(User.email == email)
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def update(self, user: User) -> User:
        """Update an existing user.

        Args:
            user: User object with updated fields

        Returns:
            User: The updated user
        """
        self.session.add(user)
        await self.session.flush()
        await self.session.refresh(user)

        logger.info("user_updated", user_id=user.id)
        return user

    async def delete(self, user_id: int) -> bool:
        """Delete a user by ID.

        Args:
            user_id: ID of the user to delete

        Returns:
            bool: True if deleted, False if not found
        """
        user = await self.find_by_id(user_id)
        if not user:
            return False

        await self.session.delete(user)
        logger.info("user_deleted", user_id=user_id)
        return True

    async def exists_by_email(self, email: str) -> bool:
        """Check if a user exists with given email.

        Args:
            email: Email address to check

        Returns:
            bool: True if user exists, False otherwise
        """
        user = await self.find_by_email(email)
        return user is not None
