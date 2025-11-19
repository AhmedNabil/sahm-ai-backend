"""Database configuration and initialization."""

import logging
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlmodel import SQLModel

from src.core.config import settings
from src.core.logging import logger
from src.core.metrics import db_connections

# Disable verbose aiosqlite/SQLAlchemy logging
logging.getLogger("aiosqlite").setLevel(logging.WARNING)
logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
logging.getLogger("sqlalchemy.pool").setLevel(logging.WARNING)


class DatabaseManager:
    """Database connection manager with connection pooling.

    Manages PostgreSQL connections with async engine and connection pool.
    Follows best practices for production deployments.
    """

    _engine: AsyncEngine | None = None
    _session_factory: sessionmaker | None = None

    @classmethod
    def get_engine(cls) -> AsyncEngine:
        """Get or create the database engine.

        Returns:
            AsyncEngine: The SQLAlchemy async engine
        """
        if cls._engine is None:
            # Convert postgres:// to postgresql+asyncpg://
            db_url = settings.database_url
            if db_url.startswith("postgresql://"):
                db_url = db_url.replace("postgresql://", "postgresql+asyncpg://", 1)
            elif db_url.startswith("postgres://"):
                db_url = db_url.replace("postgres://", "postgresql+asyncpg://", 1)
            elif db_url.startswith("sqlite"):
                # For development/testing with SQLite
                db_url = db_url.replace("sqlite:///", "sqlite+aiosqlite:///", 1)

            cls._engine = create_async_engine(
                db_url,
                # Connection Pool Settings (Best Practices)
                # Note: Async engines use AsyncPool by default, no need to specify poolclass
                pool_size=settings.postgres_pool_size,  # Max connections in pool
                max_overflow=settings.postgres_max_overflow,  # Extra connections when pool full
                pool_timeout=30,  # Timeout waiting for connection (seconds)
                pool_recycle=3600,  # Recycle connections after 1 hour
                pool_pre_ping=True,  # Test connections before using (prevents stale connections)
                # Performance Settings
                echo=False,  # Disable SQL logging (too verbose) - set to True for debugging
                echo_pool=False,  # Don't log pool events
            )

            logger.info(
                "database_engine_created",
                pool_size=settings.postgres_pool_size,
                max_overflow=settings.postgres_max_overflow,
                environment=settings.environment.value,
            )

        return cls._engine

    @classmethod
    def get_session_factory(cls) -> sessionmaker:
        """Get or create the session factory.

        Returns:
            sessionmaker: Factory for creating database sessions
        """
        if cls._session_factory is None:
            cls._session_factory = sessionmaker(
                bind=cls.get_engine(),
                class_=AsyncSession,
                expire_on_commit=False,  # Don't expire objects after commit
                autocommit=False,
                autoflush=False,
            )

        return cls._session_factory

    @classmethod
    async def create_tables(cls) -> None:
        """Create all database tables.

        This should be called during application startup.
        """
        engine = cls.get_engine()

        async with engine.begin() as conn:
            # Import all models to ensure they're registered
            from src.models.session import Session  # noqa: F401
            from src.models.user import User  # noqa: F401

            await conn.run_sync(SQLModel.metadata.create_all)

        logger.info("database_tables_created")

    @classmethod
    async def close(cls) -> None:
        """Close the database engine and cleanup connections."""
        if cls._engine is not None:
            await cls._engine.dispose()
            cls._engine = None
            cls._session_factory = None
            # Update metric
            db_connections.set(0)
            logger.info("database_connections_closed")

    @classmethod
    def update_connection_metrics(cls) -> None:
        """Update database connection metrics for monitoring."""
        if cls._engine is not None:
            pool = cls._engine.pool
            # Get pool statistics
            checked_out = pool.checkedout()
            db_connections.set(checked_out)
            logger.debug("database_metrics_updated", checked_out=checked_out)


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """Get a database session (dependency injection for FastAPI).

    Usage in FastAPI endpoints:
        @router.get("/")
        async def endpoint(session: AsyncSession = Depends(get_session)):
            # Use session here
            pass

    Yields:
        AsyncSession: Database session
    """
    session_factory = DatabaseManager.get_session_factory()
    session = session_factory()

    try:
        # Update metrics when session is acquired
        DatabaseManager.update_connection_metrics()
        yield session
        await session.commit()
    except Exception:
        await session.rollback()
        raise
    finally:
        await session.close()
        # Update metrics after session is closed
        DatabaseManager.update_connection_metrics()
