"""Schemas package for data validation and serialization.

This package provides Pydantic schemas for API request/response validation,
data transfer objects, and serialization/deserialization logic.
"""

from .agents import (
    AgentChatRequest,
    AgentChatResponse,
    AgentCreate,
    AgentResponse,
    AgentUpdate,
)
from .api_keys import APIKeyCreate, APIKeyListResponse, APIKeyResponse
from .auth import TokenResponse, UserCreate, UserResponse
from .tasks import (
    TaskCreate,
    TaskExecuteRequest,
    TaskExecuteResponse,
    TaskResponse,
    TaskUpdate,
)

__all__ = [
    # Authentication schemas
    "UserCreate",
    "UserResponse",
    "TokenResponse",
    # API Key schemas
    "APIKeyCreate",
    "APIKeyResponse",
    "APIKeyListResponse",
    # Agent schemas
    "AgentCreate",
    "AgentUpdate",
    "AgentResponse",
    "AgentChatRequest",
    "AgentChatResponse",
    # Task schemas
    "TaskCreate",
    "TaskUpdate",
    "TaskResponse",
    "TaskExecuteRequest",
    "TaskExecuteResponse",
]
