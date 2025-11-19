"""Base domain models and value objects.

This module provides the foundation for domain modeling using proper OOP principles,
encapsulation, and immutability where appropriate.
"""

from abc import ABC
from datetime import datetime
from typing import Any, TypeVar
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, validator

from src.enums.domain import AgentStatus, AgentType, Priority, TaskStatus

T = TypeVar("T")


class ValueObject(BaseModel, ABC):
    """Base class for value objects.

    Value objects are immutable and compared by value rather than identity.
    They encapsulate primitive types and provide validation and behavior.
    """

    class Config:
        # Make value objects immutable
        allow_mutation = False
        # Validate on assignment
        validate_assignment = True
        # Use enums by value
        use_enum_values = True


class Entity(BaseModel, ABC):
    """Base class for domain entities.

    Entities have identity and can be mutated over time.
    They are compared by their unique identifier.
    """

    id: UUID = Field(default_factory=uuid4, description="Unique identifier")
    created_at: datetime = Field(
        default_factory=datetime.utcnow, description="Creation timestamp"
    )
    updated_at: datetime = Field(
        default_factory=datetime.utcnow, description="Last update timestamp"
    )

    def __eq__(self, other) -> bool:
        """Compare entities by their ID."""
        if not isinstance(other, Entity):
            return False
        return self.id == other.id

    def __hash__(self) -> int:
        """Hash entities by their ID."""
        return hash(self.id)

    class Config:
        # Validate on assignment
        validate_assignment = True
        # Keep enum instances instead of converting to values
        # This allows accessing .name attribute for filtering
        use_enum_values = False


class AggregateRoot(Entity, ABC):
    """Base class for aggregate roots.

    Aggregate roots are the entry points to aggregates and maintain
    consistency boundaries within the domain.
    """

    version: int = Field(default=1, description="Version for optimistic locking")

    def increment_version(self) -> None:
        """Increment the version for optimistic locking."""
        self.version += 1
        self.updated_at = datetime.utcnow()


class DomainEvent(BaseModel, ABC):
    """Base class for domain events.

    Domain events represent something important that happened in the domain.
    They are immutable and contain all the data needed to understand what happened.
    """

    event_id: UUID = Field(default_factory=uuid4, description="Unique event identifier")
    occurred_at: datetime = Field(
        default_factory=datetime.utcnow, description="When the event occurred"
    )
    aggregate_id: UUID = Field(
        description="ID of the aggregate that generated this event"
    )
    event_version: int = Field(
        description="Version of the aggregate when event occurred"
    )

    class Config:
        # Make events immutable
        allow_mutation = False


# Value Objects
class AgentName(ValueObject):
    """Value object for agent names with validation."""

    value: str = Field(min_length=1, max_length=100, description="Agent name")

    @validator("value")
    def validate_name(cls, v):
        if not v.strip():
            raise ValueError("Agent name cannot be empty")
        if any(char in v for char in ["<", ">", "&", '"', "'"]):
            raise ValueError("Agent name contains invalid characters")
        return v.strip()

    def __str__(self) -> str:
        return self.value


class AgentDescription(ValueObject):
    """Value object for agent descriptions."""

    value: str = Field(max_length=500, description="Agent description")

    @validator("value")
    def validate_description(cls, v):
        return v.strip() if v else ""

    def __str__(self) -> str:
        return self.value


class Configuration(ValueObject):
    """Value object for configuration data."""

    data: dict[str, Any] = Field(default_factory=dict, description="Configuration data")

    def get(self, key: str, default: Any = None) -> Any:
        """Get a configuration value."""
        return self.data.get(key, default)

    def has(self, key: str) -> bool:
        """Check if a configuration key exists."""
        return key in self.data

    def with_value(self, key: str, value: Any) -> "Configuration":
        """Return a new Configuration with the added/updated value."""
        new_data = self.data.copy()
        new_data[key] = value
        return Configuration(data=new_data)


# Domain Models
class Agent(AggregateRoot):
    """Domain model for AI agents."""

    name: AgentName = Field(description="Agent name")
    description: AgentDescription = Field(description="Agent description")
    agent_type: AgentType = Field(description="Type of agent")
    status: AgentStatus = Field(
        default=AgentStatus.INACTIVE, description="Current status"
    )
    configuration: Configuration = Field(
        default_factory=Configuration, description="Agent configuration"
    )

    # Business behavior
    def activate(self) -> None:
        """Activate the agent."""
        if self.status == AgentStatus.ERROR:
            raise ValueError("Cannot activate agent in error state")
        self.status = AgentStatus.ACTIVE
        self.increment_version()

    def deactivate(self) -> None:
        """Deactivate the agent."""
        self.status = AgentStatus.INACTIVE
        self.increment_version()

    def pause(self) -> None:
        """Pause the agent."""
        if self.status != AgentStatus.ACTIVE:
            raise ValueError("Can only pause active agents")
        self.status = AgentStatus.PAUSED
        self.increment_version()

    def resume(self) -> None:
        """Resume a paused agent."""
        if self.status != AgentStatus.PAUSED:
            raise ValueError("Can only resume paused agents")
        self.status = AgentStatus.ACTIVE
        self.increment_version()

    def update_configuration(self, config: Configuration) -> None:
        """Update agent configuration."""
        self.configuration = config
        self.increment_version()

    def is_operational(self) -> bool:
        """Check if agent can execute tasks."""
        return self.status.is_operational()

    def can_execute_task(self) -> bool:
        """Check if agent can execute a new task."""
        return self.status == AgentStatus.ACTIVE


class Task(AggregateRoot):
    """Domain model for tasks executed by agents."""

    name: str = Field(min_length=1, max_length=200, description="Task name")
    description: str = Field(
        default="", max_length=1000, description="Task description"
    )
    agent_id: UUID | None = Field(
        default=None, description="ID of the agent executing this task"
    )
    status: TaskStatus = Field(
        default=TaskStatus.PENDING, description="Current task status"
    )
    priority: Priority = Field(default=Priority.NORMAL, description="Task priority")
    input_data: dict[str, Any] = Field(
        default_factory=dict, description="Task input data"
    )
    output_data: dict[str, Any] | None = Field(
        default=None, description="Task output data"
    )
    error_message: str | None = Field(
        default=None, description="Error message if task failed"
    )
    started_at: datetime | None = Field(default=None, description="Task start time")
    completed_at: datetime | None = Field(
        default=None, description="Task completion time"
    )

    # Business behavior
    def start(self) -> None:
        """Start task execution."""
        if self.status != TaskStatus.PENDING:
            raise ValueError("Can only start pending tasks")
        self.status = TaskStatus.RUNNING
        self.started_at = datetime.utcnow()
        self.increment_version()

    def complete(self, output_data: dict[str, Any]) -> None:
        """Mark task as completed with output data."""
        if self.status != TaskStatus.RUNNING:
            raise ValueError("Can only complete running tasks")
        self.status = TaskStatus.COMPLETED
        self.output_data = output_data
        self.completed_at = datetime.utcnow()
        self.increment_version()

    def fail(self, error_message: str) -> None:
        """Mark task as failed with error message."""
        if self.status not in [TaskStatus.PENDING, TaskStatus.RUNNING]:
            raise ValueError("Can only fail pending or running tasks")
        self.status = TaskStatus.FAILED
        self.error_message = error_message
        self.completed_at = datetime.utcnow()
        self.increment_version()

    def cancel(self) -> None:
        """Cancel the task."""
        if self.status.is_final():
            raise ValueError("Cannot cancel completed tasks")
        self.status = TaskStatus.CANCELLED
        self.completed_at = datetime.utcnow()
        self.increment_version()

    def is_finished(self) -> bool:
        """Check if task is in a final state."""
        return self.status.is_final()

    def duration(self) -> float | None:
        """Get task duration in seconds."""
        if self.started_at and self.completed_at:
            return (self.completed_at - self.started_at).total_seconds()
        return None


# Domain Events
class AgentActivated(DomainEvent):
    """Event raised when an agent is activated."""

    agent_id: UUID = Field(description="ID of the activated agent")
    agent_name: str = Field(description="Name of the activated agent")


class AgentDeactivated(DomainEvent):
    """Event raised when an agent is deactivated."""

    agent_id: UUID = Field(description="ID of the deactivated agent")
    agent_name: str = Field(description="Name of the deactivated agent")


class TaskStarted(DomainEvent):
    """Event raised when a task starts execution."""

    task_id: UUID = Field(description="ID of the started task")
    agent_id: UUID = Field(description="ID of the agent executing the task")
    task_name: str = Field(description="Name of the task")


class TaskCompleted(DomainEvent):
    """Event raised when a task completes successfully."""

    task_id: UUID = Field(description="ID of the completed task")
    agent_id: UUID = Field(description="ID of the agent that executed the task")
    task_name: str = Field(description="Name of the task")
    duration_seconds: float = Field(description="Task execution duration in seconds")


class TaskFailed(DomainEvent):
    """Event raised when a task fails."""

    task_id: UUID = Field(description="ID of the failed task")
    agent_id: UUID = Field(description="ID of the agent that was executing the task")
    task_name: str = Field(description="Name of the task")
    error_message: str = Field(description="Error message")
