"""Unit tests for user repository.

Test file: tests/test_user_repository.py
"""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlmodel import SQLModel

from src.infrastructure.repositories.user_repository import UserRepository


@pytest.fixture
async def db_session():
    """Create an in-memory SQLite database for testing."""
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        echo=False,
    )

    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)

    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        yield session

    await engine.dispose()


@pytest.fixture
def user_repository(db_session):
    """Create user repository with test session."""
    return UserRepository(db_session)


@pytest.mark.asyncio
async def test_create_user_success(user_repository):
    """Test creating a new user successfully."""
    # Arrange
    email = "test@example.com"
    hashed_password = "hashed_password_123"
    given_name = "John"
    family_name = "Doe"

    # Act
    user = await user_repository.create(
        email=email,
        hashed_password=hashed_password,
        given_name=given_name,
        family_name=family_name,
    )

    # Assert
    assert user.id is not None
    assert user.email == email
    assert user.given_name == given_name
    assert user.family_name == family_name
    assert user.hashed_password == hashed_password
    assert user.created_at is not None


@pytest.mark.asyncio
async def test_find_by_email_existing_user(user_repository):
    """Test finding an existing user by email."""
    # Arrange
    email = "existing@example.com"
    await user_repository.create(
        email=email,
        hashed_password="password_hash",
    )

    # Act
    found_user = await user_repository.find_by_email(email)

    # Assert
    assert found_user is not None
    assert found_user.email == email


@pytest.mark.asyncio
async def test_find_by_email_nonexistent_user(user_repository):
    """Test finding a nonexistent user returns None."""
    # Arrange
    email = "nonexistent@example.com"

    # Act
    found_user = await user_repository.find_by_email(email)

    # Assert
    assert found_user is None


@pytest.mark.asyncio
async def test_exists_by_email_true(user_repository):
    """Test checking if email exists returns True for existing user."""
    # Arrange
    email = "exists@example.com"
    await user_repository.create(
        email=email,
        hashed_password="password_hash",
    )

    # Act
    exists = await user_repository.exists_by_email(email)

    # Assert
    assert exists is True


@pytest.mark.asyncio
async def test_exists_by_email_false(user_repository):
    """Test checking if email exists returns False for nonexistent user."""
    # Arrange
    email = "notexists@example.com"

    # Act
    exists = await user_repository.exists_by_email(email)

    # Assert
    assert exists is False


@pytest.mark.asyncio
async def test_update_user(user_repository):
    """Test updating user information."""
    # Arrange
    user = await user_repository.create(
        email="update@example.com",
        hashed_password="old_hash",
    )

    # Act
    user.given_name = "Updated"
    user.family_name = "Name"
    updated_user = await user_repository.update(user)

    # Assert
    assert updated_user.given_name == "Updated"
    assert updated_user.family_name == "Name"
    assert updated_user.updated_at > updated_user.created_at


@pytest.mark.asyncio
async def test_delete_user_success(user_repository):
    """Test deleting an existing user."""
    # Arrange
    user = await user_repository.create(
        email="delete@example.com",
        hashed_password="hash",
    )

    # Act
    deleted = await user_repository.delete(user.id)

    # Assert
    assert deleted is True

    # Verify user is gone
    found = await user_repository.find_by_id(user.id)
    assert found is None


@pytest.mark.asyncio
async def test_delete_user_nonexistent(user_repository):
    """Test deleting a nonexistent user returns False."""
    # Arrange
    nonexistent_id = 999999

    # Act
    deleted = await user_repository.delete(nonexistent_id)

    # Assert
    assert deleted is False
