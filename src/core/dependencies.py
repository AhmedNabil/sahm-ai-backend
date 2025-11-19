"""Dependency injection container for the application.

This module provides FastAPI dependency functions that inject
concrete implementations of abstractions into endpoints.
"""

from collections.abc import AsyncGenerator

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.abstractions import AgentRepository, LLMService, TaskRepository
from src.core.config import Settings, get_settings
from src.infrastructure.database import get_session
from src.infrastructure.llm_service import OpenAILLMService
from src.infrastructure.repositories.agent_repository import AgentRepositoryImpl
from src.infrastructure.repositories.task_repository import TaskRepositoryImpl


# Repository Dependencies
async def get_agent_repository(
    session: AsyncSession = Depends(get_session),
) -> AsyncGenerator[AgentRepository, None]:
    """Provide AgentRepository dependency.

    Args:
        session: Database session from get_session dependency

    Yields:
        AgentRepository implementation
    """
    yield AgentRepositoryImpl(session)


async def get_task_repository(
    session: AsyncSession = Depends(get_session),
) -> AsyncGenerator[TaskRepository, None]:
    """Provide TaskRepository dependency.

    Args:
        session: Database session from get_session dependency

    Yields:
        TaskRepository implementation
    """
    yield TaskRepositoryImpl(session)


# Service Dependencies
async def get_llm_service(
    settings: Settings = Depends(get_settings),
) -> LLMService:
    """Provide LLMService dependency.

    Args:
        settings: Application settings

    Returns:
        LLMService implementation
    """
    return OpenAILLMService(
        api_key=(
            settings.openai_api_key.get_secret_value()
            if settings.openai_api_key
            else None
        ),
        model=settings.openai_model_name,
        temperature=settings.default_llm_temperature,
    )


# Convenience type aliases for cleaner endpoint signatures
AgentRepositoryDep = Depends(get_agent_repository)
TaskRepositoryDep = Depends(get_task_repository)
LLMServiceDep = Depends(get_llm_service)
