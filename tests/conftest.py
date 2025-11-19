"""Unit tests configuration module.

This module provides pytest fixtures and configuration for testing
the AI Agents Service application.

Best Practice: Use in-memory SQLite for fast, isolated unit tests.
Use PostgreSQL only for integration/E2E tests.
"""

import os
from collections.abc import AsyncGenerator, Generator
from pathlib import Path

import pytest
from dotenv import load_dotenv
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlmodel import SQLModel

# Load test environment file
test_env_path = Path(__file__).parent.parent / ".env.test"
if test_env_path.exists():
    load_dotenv(test_env_path, override=True)

# Set test environment variables
os.environ["ENV"] = "test"
os.environ["DEBUG"] = "true"
os.environ["LOG_LEVEL"] = "DEBUG"
os.environ["RATE_LIMIT_ENABLED"] = "false"

# In-memory SQLite for fast tests (not PostgreSQL!)
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="function")
async def test_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Create isolated in-memory database session for each test.

    This is the BEST PRACTICE for unit tests:
    - Fast (in-memory)
    - Isolated (each test gets fresh DB)
    - No external dependencies (no Docker needed)

    Yields:
        AsyncSession for database operations
    """
    # Create engine for in-memory SQLite
    engine = create_async_engine(
        TEST_DATABASE_URL,
        echo=False,
        connect_args={"check_same_thread": False},
    )

    # Create all tables
    async with engine.begin() as conn:
        # Import models to register them with SQLModel
        from src.models.agent_orm import AgentORM
        from src.models.session import Session
        from src.models.user import User
        from src.models.api_key import APIKey  # Add API Key model

        await conn.run_sync(SQLModel.metadata.create_all)

    # Create session factory
    async_session_factory = sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autocommit=False,
        autoflush=False,
    )

    # Create session for test
    async with async_session_factory() as session:
        yield session
        # Rollback after test for isolation
        await session.rollback()

    # Cleanup
    await engine.dispose()


@pytest.fixture(scope="function")
def test_app() -> Generator[TestClient, None, None]:
    """Create test FastAPI application with fresh database for each test.

    This fixture creates a single in-memory database that persists
    across all requests within a single test, allowing data created
    in one request to be visible in subsequent requests within the same test.
    Each test gets a completely fresh database.

    Yields:
        TestClient: FastAPI test client for making requests
    """
    from src.infrastructure.database import get_session
    from src.main import app

    # Create a simple in-memory database for this test app instance
    from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
    from sqlalchemy.orm import sessionmaker
    from sqlmodel import SQLModel
    import asyncio

    TEST_DB_URL = "sqlite+aiosqlite:///:memory:"

    # Create engine and session factory for this specific test
    test_engine = create_async_engine(
        TEST_DB_URL,
        echo=False,
        connect_args={"check_same_thread": False},
    )

    TestSessionFactory = sessionmaker(
        bind=test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autocommit=False,
        autoflush=False,
    )

    # Create tables once for this test
    async def create_tables():
        async with test_engine.begin() as conn:
            from src.models.agent_orm import AgentORM
            from src.models.session import Session
            from src.models.user import User
            from src.models.task_orm import TaskORM

            await conn.run_sync(SQLModel.metadata.create_all)

    asyncio.run(create_tables())

    # Override the get_session dependency to use the same database
    async def override_get_session() -> AsyncGenerator[AsyncSession, None]:
        # Provide session - each request gets its own session but same database
        async with TestSessionFactory() as session:
            yield session
            # Commit changes so they persist across requests within same test
            await session.commit()

    app.dependency_overrides[get_session] = override_get_session

    with TestClient(app, raise_server_exceptions=True) as client:
        yield client

    # Clean up after test completes
    app.dependency_overrides.clear()
    asyncio.run(test_engine.dispose())


@pytest.fixture
def sample_agent_data() -> dict:
    """Sample agent data for testing.

    Returns:
        dict: Agent creation payload
    """
    return {
        "name": "Test Agent",
        "description": "A test agent for unit testing",
        "agent_type": "chat",
        "config": {
            "model": "gpt-4",
            "temperature": 0.7,
        },
    }


@pytest.fixture
def sample_task_data() -> dict:
    """Sample task data for testing.

    Returns:
        dict: Task creation payload
    """
    return {
        "title": "Test Task",
        "description": "A test task for unit testing",
        "priority": "high",  # String matching Priority enum name
        "input_data": {
            "query": "test query",
        },
    }


@pytest.fixture
async def test_user(test_db_session: AsyncSession):
    """Create a test user for authentication.

    Args:
        test_db_session: Database session fixture

    Returns:
        User: Created test user
    """
    from src.models.user import User
    from passlib.context import CryptContext

    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

    user = User(
        email="test@example.com",
        hashed_password=pwd_context.hash("Test123!@#"),
        full_name="Test User",
        is_active=True,
    )
    test_db_session.add(user)
    await test_db_session.commit()
    await test_db_session.refresh(user)
    return user


@pytest.fixture
def auth_headers(test_user):
    """Generate authentication headers with JWT token.

    Args:
        test_user: Test user fixture

    Returns:
        dict: Headers with Authorization token
    """
    from src.utils.auth import create_access_token

    token = create_access_token(str(test_user.id))
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def test_api_key(test_db_session: AsyncSession, test_user):
    """Create a test API key for authentication.

    Args:
        test_db_session: Database session fixture
        test_user: Test user fixture

    Returns:
        tuple: (APIKey model, raw_key string)
    """
    from src.models.api_key import APIKey
    import secrets
    import hashlib
    from datetime import datetime, timezone, timedelta

    # Generate API key
    raw_key = f"sk_test_{secrets.token_urlsafe(32)}"
    hashed_key = hashlib.sha256(raw_key.encode()).hexdigest()

    api_key = APIKey(
        name="Test API Key",
        key_hash=hashed_key,
        user_id=test_user.id,
        expires_at=datetime.now(timezone.utc) + timedelta(days=30),
        is_active=True,
    )
    test_db_session.add(api_key)
    await test_db_session.commit()
    await test_db_session.refresh(api_key)

    return api_key, raw_key


@pytest.fixture
def api_key_headers(test_api_key):
    """Generate authentication headers with API key.

    Args:
        test_api_key: Test API key fixture

    Returns:
        dict: Headers with X-API-Key
    """
    _, raw_key = test_api_key
    return {"X-API-Key": raw_key}
