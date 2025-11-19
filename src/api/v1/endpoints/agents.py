"""Agent management endpoints.

This module provides CRUD operations for AI agents including creation,
retrieval, update, and deletion of agent configurations.
"""

import asyncio
import random
import time
from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request
from pydantic import BaseModel, Field

from src.consts.app import (
    DEFAULT_PAGE_SIZE,
    MAX_AGENT_DESCRIPTION_LENGTH,
    MAX_AGENT_NAME_LENGTH,
    MAX_PAGE_SIZE,
)
from src.consts.http import HTTPStatus
from src.core.abstractions import AgentRepository
from src.core.dependencies import get_agent_repository
from src.core.limiter import limiter
from src.core.logging import get_logger
from src.core.metrics import (
    llm_calls_total,
    llm_inference_duration_seconds,
    orders_processed,
)
from src.enums.domain import AgentStatus, AgentType
from src.models.api_key import APIKey
from src.models.domain import (
    Agent,
    AgentDescription,
    AgentName,
    Configuration,
)
from src.models.user import User
from src.utils.dual_auth import get_current_user_or_api_key

logger = get_logger(__name__)

router = APIRouter()


# Request/Response Models
class AgentCreate(BaseModel):
    """Schema for creating a new agent."""

    name: str = Field(
        ...,
        min_length=1,
        max_length=MAX_AGENT_NAME_LENGTH,
        description="Agent name",
        examples=["Chat Assistant"],
    )
    description: str = Field(
        ...,
        min_length=1,
        max_length=MAX_AGENT_DESCRIPTION_LENGTH,
        description="Agent description",
        examples=["A helpful AI assistant for customer support"],
    )
    agent_type: str = Field(
        default="chat",
        description="Type of agent",
        examples=["chat", "task", "analysis"],
    )
    config: dict[str, Any] = Field(
        default_factory=dict,
        description="Agent configuration",
    )


class AgentUpdate(BaseModel):
    """Schema for updating an agent."""

    name: str | None = Field(
        None,
        min_length=1,
        max_length=MAX_AGENT_NAME_LENGTH,
        description="Agent name",
    )
    description: str | None = Field(
        None,
        min_length=1,
        max_length=MAX_AGENT_DESCRIPTION_LENGTH,
        description="Agent description",
    )
    agent_type: str | None = Field(
        None,
        description="Type of agent",
    )
    config: dict[str, Any] | None = Field(
        None,
        description="Agent configuration",
    )
    status: str | None = Field(
        None,
        description="Agent status",
        examples=["active", "inactive"],
    )


class AgentResponse(BaseModel):
    """Schema for agent response."""

    id: UUID = Field(..., description="Agent unique identifier")
    name: str = Field(..., description="Agent name")
    description: str = Field(..., description="Agent description")
    agent_type: str = Field(..., description="Type of agent")
    status: str = Field(..., description="Agent status")
    config: dict[str, Any] = Field(..., description="Agent configuration")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")


class AgentListResponse(BaseModel):
    """Schema for paginated agent list response."""

    items: list[AgentResponse] = Field(..., description="List of agents")
    total: int = Field(..., description="Total number of agents")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Number of items per page")
    has_more: bool = Field(..., description="Whether there are more pages")


def _domain_to_response(agent: Agent) -> AgentResponse:
    """Convert domain Agent entity to AgentResponse DTO.

    Args:
        agent: Domain Agent entity with ValueObjects

    Returns:
        AgentResponse: Pydantic response model
    """
    return AgentResponse(
        id=agent.id,
        name=agent.name.value,
        description=agent.description.value,
        agent_type=(
            agent.agent_type.value
            if hasattr(agent.agent_type, "value")
            else agent.agent_type
        ),
        status=agent.status.value if hasattr(agent.status, "value") else agent.status,
        config=agent.configuration.data,
        created_at=agent.created_at,
        updated_at=agent.updated_at,
    )


@router.post(
    "",
    response_model=AgentResponse,
    status_code=HTTPStatus.CREATED,
    summary="Create Agent",
    description="Create a new AI agent with the specified configuration",
)
@limiter.limit("100 per minute")  # Moderate rate limit for writes
async def create_agent(
    agent_data: AgentCreate,
    request: Request,
    auth: User | APIKey = Depends(get_current_user_or_api_key),
    repo: AgentRepository = Depends(get_agent_repository),
) -> AgentResponse:
    """Create a new agent.

    Args:
        agent_data: Agent creation data
        request: FastAPI request object (required for rate limiting)
        auth: Authenticated user or API key
        repo: Injected AgentRepository dependency

    Returns:
        AgentResponse: Created agent information

    Example Request:
        ```json
        {
            "name": "Customer Support Bot",
            "description": "AI assistant for handling customer inquiries",
            "agent_type": "chat",
            "config": {
                "model": "gpt-4",
                "temperature": 0.7
            }
        }
        ```
    """
    logger.info(
        "creating_agent",
        agent_name=agent_data.name,
        agent_type=agent_data.agent_type,
    )

    # Simulate LLM inference for agent creation (for demo purposes)
    start_time = time.time()
    # Simulate some processing time (0.1 to 1.0 seconds)
    await asyncio.sleep(random.uniform(0.1, 1.0))
    duration = time.time() - start_time

    # Record LLM metrics
    llm_calls_total.labels(model="gpt-4").inc()
    llm_inference_duration_seconds.labels(model="gpt-4").observe(duration)

    # Increment orders processed counter (treating agent creation as an "order")
    orders_processed.inc()

    # Create domain entity with ValueObjects
    agent = Agent(
        id=uuid4(),
        name=AgentName(value=agent_data.name),
        description=AgentDescription(value=agent_data.description),
        agent_type=AgentType(agent_data.agent_type),
        status=AgentStatus("active"),
        configuration=Configuration(data=agent_data.config),
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )

    # Save using repository
    saved_agent = await repo.save(agent)

    logger.info("agent_created", agent_id=str(saved_agent.id))

    return _domain_to_response(saved_agent)


@router.get(
    "",
    response_model=AgentListResponse,
    status_code=HTTPStatus.OK,
    summary="List Agents",
    description="Get a paginated list of all agents",
)
@limiter.limit("1000 per minute")  # Generous rate limit for reads
async def list_agents(
    request: Request,
    auth: User | APIKey = Depends(get_current_user_or_api_key),
    repo: AgentRepository = Depends(get_agent_repository),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(
        DEFAULT_PAGE_SIZE,
        ge=1,
        le=MAX_PAGE_SIZE,
        description="Items per page",
    ),
    status: str | None = Query(None, description="Filter by status"),
    agent_type: str | None = Query(None, description="Filter by type"),
) -> AgentListResponse:
    """Get paginated list of agents.

    Args:
        request: FastAPI request object (required for rate limiting)
        auth: Authenticated user or API key
        repo: Injected AgentRepository dependency
        page: Page number (1-indexed)
        page_size: Number of items per page
        status: Optional status filter
        agent_type: Optional type filter

    Returns:
        AgentListResponse: Paginated list of agents
    """
    logger.debug(
        "listing_agents",
        page=page,
        page_size=page_size,
        status=status,
        agent_type=agent_type,
    )

    # Fetch filtered agents from repository
    if status:
        agents = await repo.find_by_status(AgentStatus(status))
    else:
        agents = await repo.find_all()

    # Apply type filter if needed (defensive: handle both string and AgentType)
    if agent_type:
        agents = [
            a
            for a in agents
            if (
                a.agent_type.value
                if hasattr(a.agent_type, "value")
                else str(a.agent_type)
            )
            == agent_type
        ]

    # Sort by created_at descending
    agents.sort(key=lambda x: x.created_at, reverse=True)

    # Pagination
    total = len(agents)
    start = (page - 1) * page_size
    end = start + page_size
    items = agents[start:end]

    has_more = end < total

    return AgentListResponse(
        items=[_domain_to_response(agent) for agent in items],
        total=total,
        page=page,
        page_size=page_size,
        has_more=has_more,
    )


@router.get(
    "/{agent_id}",
    response_model=AgentResponse,
    status_code=HTTPStatus.OK,
    summary="Get Agent",
    description="Get a specific agent by ID",
)
@limiter.limit("1000 per minute")  # Generous rate limit for reads
async def get_agent(
    agent_id: UUID = Path(..., description="Agent ID"),
    request: Request = None,
    auth: User | APIKey = Depends(get_current_user_or_api_key),
    repo: AgentRepository = Depends(get_agent_repository),
) -> AgentResponse:
    """Get agent by ID.

    Args:
        agent_id: Agent unique identifier
        request: FastAPI request object (required for rate limiting)
        auth: Authenticated user or API key
        repo: Injected AgentRepository dependency

    Returns:
        AgentResponse: Agent information

    Raises:
        HTTPException: If agent not found (404)
    """
    logger.debug("getting_agent", agent_id=str(agent_id))

    agent = await repo.find_by_id(agent_id)

    if not agent:
        logger.warning("agent_not_found", agent_id=str(agent_id))
        raise HTTPException(
            status_code=HTTPStatus.NOT_FOUND,
            detail=f"Agent with ID {agent_id} not found",
        )

    return _domain_to_response(agent)


@router.put(
    "/{agent_id}",
    response_model=AgentResponse,
    status_code=HTTPStatus.OK,
    summary="Update Agent",
    description="Update an existing agent's configuration",
)
@limiter.limit("100 per minute")
async def update_agent(
    agent_id: UUID = Path(..., description="Agent ID"),
    agent_data: AgentUpdate = ...,
    request: Request = None,
    auth: User | APIKey = Depends(get_current_user_or_api_key),
    repo: AgentRepository = Depends(get_agent_repository),
) -> AgentResponse:
    """Update agent.

    Args:
        agent_id: Agent unique identifier
        agent_data: Agent update data
        request: FastAPI request object (required for rate limiting)
        auth: Authenticated user or API key
        repo: Injected AgentRepository dependency

    Returns:
        AgentResponse: Updated agent information

    Raises:
        HTTPException: If agent not found (404)
    """
    logger.info("updating_agent", agent_id=str(agent_id))

    agent = await repo.find_by_id(agent_id)

    if not agent:
        logger.warning("agent_not_found", agent_id=str(agent_id))
        raise HTTPException(
            status_code=HTTPStatus.NOT_FOUND,
            detail=f"Agent with ID {agent_id} not found",
        )

    # Update fields - rebuild entity with new values
    update_data = agent_data.model_dump(exclude_unset=True)

    # Build updated agent (ValueObjects are immutable, need to rebuild)
    updated_values = {
        "id": agent.id,
        "name": (
            AgentName(value=update_data["name"])
            if "name" in update_data
            else agent.name
        ),
        "description": (
            AgentDescription(value=update_data["description"])
            if "description" in update_data
            else agent.description
        ),
        "agent_type": (
            AgentType(update_data["agent_type"])
            if "agent_type" in update_data
            else agent.agent_type
        ),
        "status": (
            AgentStatus(update_data["status"])
            if "status" in update_data
            else agent.status
        ),
        "configuration": (
            Configuration(data=update_data["config"])
            if "config" in update_data
            else agent.configuration
        ),
        "version": agent.version,
        "created_at": agent.created_at,
        "updated_at": datetime.utcnow(),
    }

    # Create new agent instance with updated values
    updated_agent_entity = Agent(**updated_values)

    # Save updated agent
    updated_agent = await repo.save(updated_agent_entity)

    logger.info("agent_updated", agent_id=str(agent_id))

    return _domain_to_response(updated_agent)


@router.delete(
    "/{agent_id}",
    status_code=HTTPStatus.NO_CONTENT,
    summary="Delete Agent",
    description="Delete an agent permanently",
)
@limiter.limit("100 per minute")
async def delete_agent(
    agent_id: UUID = Path(..., description="Agent ID"),
    request: Request = None,
    auth: User | APIKey = Depends(get_current_user_or_api_key),
    repo: AgentRepository = Depends(get_agent_repository),
) -> None:
    """Delete agent.

    Args:
        agent_id: Agent unique identifier
        request: FastAPI request object (required for rate limiting)
        auth: Authenticated user or API key
        repo: Injected AgentRepository dependency

    Raises:
        HTTPException: If agent not found (404)
    """
    logger.info("deleting_agent", agent_id=str(agent_id))

    exists = await repo.exists(agent_id)

    if not exists:
        logger.warning("agent_not_found", agent_id=str(agent_id))
        raise HTTPException(
            status_code=HTTPStatus.NOT_FOUND,
            detail=f"Agent with ID {agent_id} not found",
        )

    await repo.delete(agent_id)

    logger.info("agent_deleted", agent_id=str(agent_id))


# Chat endpoint
class ChatMessage(BaseModel):
    """Schema for chat message."""

    message: str = Field(
        ...,
        min_length=1,
        description="User message",
        examples=["What's the weather in Paris?"],
    )
    stream: bool = Field(
        default=False,
        description="Enable streaming response",
    )


class ChatResponse(BaseModel):
    """Schema for chat response."""

    response: str = Field(..., description="Agent response")
    agent_id: str = Field(..., description="Agent ID")
    duration: float = Field(..., description="Response duration in seconds")
    success: bool = Field(..., description="Success status")


@router.post(
    "/{agent_id}/chat",
    response_model=ChatResponse,
    status_code=HTTPStatus.OK,
    summary="Chat with Agent",
    description="Send a message to an agent and get a response",
)
@limiter.limit("20 per minute")
async def chat_with_agent(
    agent_id: UUID = Path(..., description="Agent ID"),
    chat_message: ChatMessage = ...,
    request: Request = None,
    auth: User | APIKey = Depends(get_current_user_or_api_key),
    repo: AgentRepository = Depends(get_agent_repository),
) -> ChatResponse:
    """Chat with an agent.

    Args:
        agent_id: Agent unique identifier
        chat_message: Chat message data
        request: FastAPI request object (required for rate limiting)
        auth: Authenticated user or API key
        repo: Injected AgentRepository dependency

    Returns:
        ChatResponse: Agent response

    Raises:
        HTTPException: If agent not found (404)

    Example Request:
        ```json
        {
            "message": "What's the weather in San Francisco?",
            "stream": false
        }
        ```
    """
    logger.info(
        "chat_with_agent",
        agent_id=str(agent_id),
        message_length=len(chat_message.message),
        stream=chat_message.stream,
    )

    # Check if agent exists using repository
    exists = await repo.exists(agent_id)

    if not exists:
        logger.warning("agent_not_found", agent_id=str(agent_id))
        raise HTTPException(
            status_code=HTTPStatus.NOT_FOUND,
            detail=f"Agent with ID {agent_id} not found",
        )

    try:
        # Import agent service
        from src.services.agent_service import agent_service

        # Create agent executor
        agent_executor = agent_service.create_agent_executor()

        # Run agent
        result = await agent_service.run_agent(
            agent=agent_executor,
            user_message=chat_message.message,
            agent_id=str(agent_id),
        )

        # Increment orders counter for successful chat
        orders_processed.inc()

        logger.info(
            "chat_completed",
            agent_id=str(agent_id),
            duration=result["duration"],
            success=result["success"],
        )

        return ChatResponse(
            response=result["response"],
            agent_id=str(agent_id),
            duration=result["duration"],
            success=result["success"],
        )

    except Exception as e:
        logger.error(
            "chat_failed",
            agent_id=str(agent_id),
            error=str(e),
        )
        raise HTTPException(
            status_code=HTTPStatus.INTERNAL_SERVER_ERROR,
            detail=f"Chat failed: {str(e)}",
        )
