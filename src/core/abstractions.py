"""Abstract base classes and interfaces for the application.

This module defines the contracts and abstractions that decouple business logic
from infrastructure concerns, following SOLID principles and dependency inversion.
"""

from abc import ABC, abstractmethod
from typing import Any, Generic, TypeVar
from uuid import UUID

from src.enums.domain import AgentStatus, TaskStatus
from src.models.domain import Agent, AggregateRoot, Task

T = TypeVar("T", bound=AggregateRoot)


class Repository(ABC, Generic[T]):
    """Abstract base class for repositories.

    Repositories provide an abstraction over data access, allowing the domain
    to work with collections of domain objects without knowing about persistence details.
    """

    @abstractmethod
    async def save(self, entity: T) -> T:
        """Save an entity to the repository.

        Args:
            entity: The entity to save

        Returns:
            The saved entity with updated metadata
        """
        pass

    @abstractmethod
    async def find_by_id(self, entity_id: UUID) -> T | None:
        """Find an entity by its ID.

        Args:
            entity_id: The unique identifier of the entity

        Returns:
            The entity if found, None otherwise
        """
        pass

    @abstractmethod
    async def find_all(self, skip: int = 0, limit: int = 100) -> list[T]:
        """Find all entities with pagination.

        Args:
            skip: Number of entities to skip
            limit: Maximum number of entities to return

        Returns:
            List of entities
        """
        pass

    @abstractmethod
    async def delete(self, entity_id: UUID) -> bool:
        """Delete an entity by its ID.

        Args:
            entity_id: The unique identifier of the entity to delete

        Returns:
            True if deleted, False if not found
        """
        pass

    @abstractmethod
    async def exists(self, entity_id: UUID) -> bool:
        """Check if an entity exists.

        Args:
            entity_id: The unique identifier of the entity

        Returns:
            True if entity exists, False otherwise
        """
        pass


class AgentRepository(Repository[Agent]):
    """Repository interface for Agent entities."""

    @abstractmethod
    async def find_by_name(self, name: str) -> Agent | None:
        """Find an agent by name.

        Args:
            name: The name of the agent

        Returns:
            The agent if found, None otherwise
        """
        pass

    @abstractmethod
    async def find_by_status(self, status: AgentStatus) -> list[Agent]:
        """Find agents by status.

        Args:
            status: The status to filter by

        Returns:
            List of agents with the specified status
        """
        pass

    @abstractmethod
    async def find_active_agents(self) -> list[Agent]:
        """Find all active agents.

        Returns:
            List of active agents
        """
        pass


class TaskRepository(Repository[Task]):
    """Repository interface for Task entities."""

    @abstractmethod
    async def find_by_agent_id(self, agent_id: UUID) -> list[Task]:
        """Find tasks by agent ID.

        Args:
            agent_id: The ID of the agent

        Returns:
            List of tasks for the specified agent
        """
        pass

    @abstractmethod
    async def find_by_status(self, status: TaskStatus) -> list[Task]:
        """Find tasks by status.

        Args:
            status: The status to filter by

        Returns:
            List of tasks with the specified status
        """
        pass

    @abstractmethod
    async def find_pending_tasks(self) -> list[Task]:
        """Find all pending tasks.

        Returns:
            List of pending tasks
        """
        pass


class EventStore(ABC):
    """Abstract interface for event store.

    Event stores persist domain events for event sourcing and audit trails.
    """

    @abstractmethod
    async def append_events(
        self, stream_id: str, events: list[Any], expected_version: int
    ) -> None:
        """Append events to a stream.

        Args:
            stream_id: Identifier for the event stream
            events: List of domain events to append
            expected_version: Expected version for optimistic concurrency control
        """
        pass

    @abstractmethod
    async def get_events(self, stream_id: str, from_version: int = 0) -> list[Any]:
        """Get events from a stream.

        Args:
            stream_id: Identifier for the event stream
            from_version: Version to start reading from

        Returns:
            List of events from the stream
        """
        pass


class UnitOfWork(ABC):
    """Abstract unit of work for managing transactions.

    Unit of work pattern maintains a list of objects affected by a business transaction
    and coordinates writing out changes and resolving concurrency problems.
    """

    @abstractmethod
    async def __aenter__(self):
        """Enter the unit of work context."""
        pass

    @abstractmethod
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Exit the unit of work context."""
        pass

    @abstractmethod
    async def commit(self) -> None:
        """Commit all changes made within this unit of work."""
        pass

    @abstractmethod
    async def rollback(self) -> None:
        """Roll back all changes made within this unit of work."""
        pass


class CacheService(ABC):
    """Abstract interface for caching service."""

    @abstractmethod
    async def get(self, key: str) -> Any | None:
        """Get value from cache.

        Args:
            key: Cache key

        Returns:
            Cached value if found, None otherwise
        """
        pass

    @abstractmethod
    async def set(self, key: str, value: Any, ttl: int | None = None) -> None:
        """Set value in cache.

        Args:
            key: Cache key
            value: Value to cache
            ttl: Time to live in seconds
        """
        pass

    @abstractmethod
    async def delete(self, key: str) -> None:
        """Delete value from cache.

        Args:
            key: Cache key to delete
        """
        pass

    @abstractmethod
    async def exists(self, key: str) -> bool:
        """Check if key exists in cache.

        Args:
            key: Cache key to check

        Returns:
            True if key exists, False otherwise
        """
        pass


class MessageBroker(ABC):
    """Abstract interface for message broker.

    Message brokers handle asynchronous communication between services
    through publish/subscribe or queue-based messaging.
    """

    @abstractmethod
    async def publish(self, topic: str, message: dict[str, Any]) -> None:
        """Publish a message to a topic.

        Args:
            topic: Topic to publish to
            message: Message data
        """
        pass

    @abstractmethod
    async def subscribe(self, topic: str, handler: callable) -> None:
        """Subscribe to a topic with a message handler.

        Args:
            topic: Topic to subscribe to
            handler: Function to handle incoming messages
        """
        pass


class LLMService(ABC):
    """Abstract interface for Large Language Model services."""

    @abstractmethod
    async def generate_completion(
        self,
        prompt: str,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        **kwargs,
    ) -> str:
        """Generate a text completion from a prompt.

        Args:
            prompt: Input prompt
            model: Model to use (if different from default)
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            **kwargs: Additional model-specific parameters

        Returns:
            Generated text completion
        """
        pass

    @abstractmethod
    async def generate_chat_completion(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        **kwargs,
    ) -> str:
        """Generate a chat completion from messages.

        Args:
            messages: List of chat messages
            model: Model to use (if different from default)
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            **kwargs: Additional model-specific parameters

        Returns:
            Generated chat response
        """
        pass


class MonitoringService(ABC):
    """Abstract interface for monitoring and observability."""

    @abstractmethod
    async def record_metric(
        self, name: str, value: float, tags: dict[str, str] | None = None
    ) -> None:
        """Record a metric value.

        Args:
            name: Metric name
            value: Metric value
            tags: Optional tags for the metric
        """
        pass

    @abstractmethod
    async def start_trace(self, operation_name: str) -> str:
        """Start a distributed trace.

        Args:
            operation_name: Name of the operation being traced

        Returns:
            Trace ID
        """
        pass

    @abstractmethod
    async def end_trace(
        self, trace_id: str, success: bool = True, error: str | None = None
    ) -> None:
        """End a distributed trace.

        Args:
            trace_id: ID of the trace to end
            success: Whether the operation was successful
            error: Error message if operation failed
        """
        pass


class SecurityService(ABC):
    """Abstract interface for security operations."""

    @abstractmethod
    async def authenticate_user(
        self, credentials: dict[str, Any]
    ) -> dict[str, Any] | None:
        """Authenticate a user with provided credentials.

        Args:
            credentials: User credentials

        Returns:
            User information if authentication successful, None otherwise
        """
        pass

    @abstractmethod
    async def authorize_action(self, user_id: str, resource: str, action: str) -> bool:
        """Check if user is authorized to perform an action on a resource.

        Args:
            user_id: ID of the user
            resource: Resource being accessed
            action: Action being performed

        Returns:
            True if authorized, False otherwise
        """
        pass

    @abstractmethod
    async def generate_token(
        self, user_id: str, claims: dict[str, Any] | None = None
    ) -> str:
        """Generate an authentication token.

        Args:
            user_id: ID of the user
            claims: Additional claims to include in token

        Returns:
            Generated token
        """
        pass

    @abstractmethod
    async def validate_token(self, token: str) -> dict[str, Any] | None:
        """Validate an authentication token.

        Args:
            token: Token to validate

        Returns:
            Token claims if valid, None otherwise
        """
        pass
