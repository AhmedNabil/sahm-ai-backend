"""Agent schemas for API requests/responses."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class AgentCreate(BaseModel):
    """Schema for creating a new agent."""

    name: str = Field(..., min_length=1, max_length=255, description="Agent name")
    description: str | None = Field(
        None, max_length=1000, description="Agent description"
    )
    type: str = Field(..., description="Agent type (conversational, task-based, etc.)")
    config: dict[str, Any] = Field(
        default_factory=dict, description="Agent configuration"
    )
    is_active: bool = Field(default=True, description="Whether agent is active")


class AgentUpdate(BaseModel):
    """Schema for updating an agent."""

    name: str | None = Field(
        None, min_length=1, max_length=255, description="Agent name"
    )
    description: str | None = Field(
        None, max_length=1000, description="Agent description"
    )
    type: str | None = Field(None, description="Agent type")
    config: dict[str, Any] | None = Field(None, description="Agent configuration")
    is_active: bool | None = Field(None, description="Whether agent is active")


class AgentResponse(BaseModel):
    """Schema for agent response."""

    id: str = Field(..., description="Agent UUID")
    name: str = Field(..., description="Agent name")
    description: str | None = Field(None, description="Agent description")
    type: str = Field(..., description="Agent type")
    config: dict[str, Any] = Field(..., description="Agent configuration")
    is_active: bool = Field(..., description="Whether agent is active")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = {"from_attributes": True}


class AgentChatRequest(BaseModel):
    """Schema for agent chat request."""

    message: str = Field(..., min_length=1, description="User message")
    session_id: str | None = Field(
        None, description="Optional session ID for context"
    )
    stream: bool = Field(default=False, description="Whether to stream the response")


class AgentChatResponse(BaseModel):
    """Schema for agent chat response."""

    response: str = Field(..., description="Agent response message")
    session_id: str = Field(..., description="Session ID")
    metadata: dict[str, Any] = Field(
        default_factory=dict, description="Response metadata"
    )
