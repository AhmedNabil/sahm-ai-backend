"""Task schemas for API requests/responses."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class TaskCreate(BaseModel):
    """Schema for creating a new task."""

    title: str = Field(..., min_length=1, max_length=255, description="Task title")
    description: str | None = Field(
        None, max_length=1000, description="Task description"
    )
    agent_id: str = Field(..., description="Agent UUID to execute the task")
    config: dict[str, Any] = Field(
        default_factory=dict, description="Task configuration"
    )
    priority: str = Field(
        default="NORMAL",
        description="Task priority (LOW, NORMAL, HIGH, URGENT, CRITICAL)",
    )


class TaskUpdate(BaseModel):
    """Schema for updating a task."""

    title: str | None = Field(
        None, min_length=1, max_length=255, description="Task title"
    )
    description: str | None = Field(
        None, max_length=1000, description="Task description"
    )
    status: str | None = Field(
        None,
        description="Task status (pending, running, completed, failed, cancelled)",
    )
    config: dict[str, Any] | None = Field(None, description="Task configuration")
    priority: str | None = Field(
        None, description="Task priority (LOW, NORMAL, HIGH, URGENT, CRITICAL)"
    )


class TaskResponse(BaseModel):
    """Schema for task response."""

    id: str = Field(..., description="Task UUID")
    name: str = Field(..., description="Task name")
    description: str | None = Field(None, description="Task description")
    agent_id: str = Field(..., description="Agent UUID")
    status: str = Field(..., description="Task status")
    config: dict[str, Any] = Field(..., description="Task configuration")
    priority: int = Field(..., description="Task priority")
    result: dict[str, Any] | None = Field(None, description="Task execution result")
    error: str | None = Field(None, description="Error message if task failed")
    started_at: datetime | None = Field(None, description="Task start timestamp")
    completed_at: datetime | None = Field(
        None, description="Task completion timestamp"
    )
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = {"from_attributes": True}


class TaskExecuteRequest(BaseModel):
    """Schema for task execution request."""

    input_data: dict[str, Any] = Field(
        default_factory=dict, description="Input data for task execution"
    )
    async_execution: bool = Field(
        default=False, description="Whether to execute task asynchronously"
    )


class TaskExecuteResponse(BaseModel):
    """Schema for task execution response."""

    task_id: str = Field(..., description="Task UUID")
    status: str = Field(..., description="Execution status")
    result: dict[str, Any] | None = Field(None, description="Execution result")
    error: str | None = Field(None, description="Error message if execution failed")
    execution_time_ms: float | None = Field(
        None, description="Execution time in milliseconds"
    )
