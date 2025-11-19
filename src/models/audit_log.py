"""Audit log model for tracking critical operations."""

from datetime import UTC, datetime

from sqlmodel import Field, SQLModel


class AuditLog(SQLModel, table=True):
    """Audit log entry for tracking user actions and system events.

    Attributes:
        id: Primary key
        timestamp: When the action occurred
        user_id: ID of user who performed the action (nullable for system events)
        action: Type of action performed (e.g., 'login', 'create_agent', 'execute_task')
        resource_type: Type of resource affected (e.g., 'user', 'agent', 'task')
        resource_id: ID of the affected resource
        ip_address: IP address of the client
        user_agent: User agent string from the request
        status: Status of the action ('success', 'failure', 'error')
        details: Additional JSON details about the action
        error_message: Error message if status is 'failure' or 'error'
    """

    __tablename__ = "audit_logs"
    __table_args__ = {"extend_existing": True}

    id: int | None = Field(default=None, primary_key=True)
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        nullable=False,
        index=True,
    )
    user_id: int | None = Field(default=None, foreign_key="users.id", index=True)
    action: str = Field(max_length=100, nullable=False, index=True)
    resource_type: str = Field(max_length=50, nullable=False, index=True)
    resource_id: str | None = Field(max_length=255, default=None, index=True)
    ip_address: str = Field(max_length=45, nullable=False)  # IPv6 max length
    user_agent: str | None = Field(max_length=500, default=None)
    status: str = Field(
        max_length=20, nullable=False, index=True
    )  # success, failure, error
    details: str | None = Field(default=None)  # JSON string for additional context
    error_message: str | None = Field(default=None)

    class Config:
        """Model configuration."""

        json_schema_extra = {
            "example": {
                "id": 1,
                "timestamp": "2024-01-15T10:30:00Z",
                "user_id": 123,
                "action": "create_agent",
                "resource_type": "agent",
                "resource_id": "agent-456",
                "ip_address": "192.168.1.100",
                "user_agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)",
                "status": "success",
                "details": '{"agent_type": "research", "name": "Research Assistant"}',
                "error_message": None,
            }
        }
