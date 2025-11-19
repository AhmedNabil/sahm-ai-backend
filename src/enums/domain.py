"""Enumerations for application domain concepts.

This module contains all enum definitions used throughout the application
to ensure type safety and consistent value handling.
"""

from enum import Enum, IntEnum


class AgentStatus(Enum):
    """Status of an AI agent."""

    ACTIVE = "active"
    INACTIVE = "inactive"
    PAUSED = "paused"
    ERROR = "error"
    MAINTENANCE = "maintenance"

    @classmethod
    def active_statuses(cls) -> list["AgentStatus"]:
        """Return list of statuses considered active."""
        return [cls.ACTIVE, cls.PAUSED]

    @property
    def is_operational(self) -> bool:
        """Check if the agent status allows operations."""
        return self in self.active_statuses()


class AgentType(Enum):
    """Types of AI agents available in the system."""

    CHAT = "chat"
    TASK = "task"
    ANALYSIS = "analysis"
    RESEARCH = "research"  # Added for research agents
    MONITORING = "monitoring"
    ORCHESTRATOR = "orchestrator"
    MONGODB = "mongodb"
    MCP = "mcp"


class Priority(IntEnum):
    """Priority levels for various operations."""

    LOW = 1
    NORMAL = 2
    HIGH = 3
    CRITICAL = 4
    URGENT = 5

    @property
    def description(self) -> str:
        """Get human-readable description of priority."""
        descriptions = {
            self.LOW: "Low priority",
            self.NORMAL: "Normal priority",
            self.HIGH: "High priority",
            self.CRITICAL: "Critical priority",
            self.URGENT: "Urgent priority",
        }
        return descriptions[self]


class LogLevel(Enum):
    """Logging levels for the application."""

    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"

    @property
    def numeric_level(self) -> int:
        """Get numeric logging level for Python logging module."""
        levels = {
            self.DEBUG: 10,
            self.INFO: 20,
            self.WARNING: 30,
            self.ERROR: 40,
            self.CRITICAL: 50,
        }
        return levels[self]


class Environment(Enum):
    """Application environment types."""

    DEVELOPMENT = "development"
    TESTING = "testing"
    STAGING = "staging"
    PRODUCTION = "production"

    @property
    def is_production(self) -> bool:
        """Check if this is a production environment."""
        return self == self.PRODUCTION

    @property
    def is_debug_enabled(self) -> bool:
        """Check if debug features should be enabled."""
        return self in [self.DEVELOPMENT, self.TESTING]


class DatabaseType(Enum):
    """Types of databases supported by the application."""

    MONGODB = "mongodb"
    SQLITE = "sqlite"
    POSTGRES = "postgres"
    MYSQL = "mysql"
    REDIS = "redis"


class AuthenticationMethod(Enum):
    """Authentication methods supported by the system."""

    JWT = "jwt"
    API_KEY = "api_key"
    OAUTH = "oauth"
    BASIC = "basic"
    BEARER = "bearer"


class OperationType(Enum):
    """Types of operations performed in the system."""

    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    EXECUTE = "execute"
    QUERY = "query"
    ANALYZE = "analyze"
    MONITOR = "monitor"


class ContentType(Enum):
    """Content types for agent inputs and outputs."""

    TEXT = "text"
    JSON = "json"
    XML = "xml"
    CSV = "csv"
    MARKDOWN = "markdown"
    HTML = "html"
    BINARY = "binary"


class TaskStatus(Enum):
    """Status of tasks executed by agents."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"

    @property
    def is_final(self) -> bool:
        """Check if this is a final status (no further transitions)."""
        return self in [self.COMPLETED, self.FAILED, self.CANCELLED, self.TIMEOUT]

    @property
    def is_active(self) -> bool:
        """Check if task is currently active."""
        return self in [self.PENDING, self.RUNNING]


class ServiceHealth(Enum):
    """Health status of services and components."""

    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"

    @property
    def is_operational(self) -> bool:
        """Check if service can handle requests."""
        return self in [self.HEALTHY, self.DEGRADED]
