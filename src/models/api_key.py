"""API key model for programmatic API access."""

from datetime import UTC, datetime

from sqlmodel import Field, SQLModel


class APIKey(SQLModel, table=True):
    """API key for programmatic authentication.

    Attributes:
        id: Primary key
        user_id: ID of user who owns this API key
        name: Descriptive name for the key (e.g., "Production Server", "Dev Environment")
        key_hash: SHA-256 hash of the API key (never store plaintext)
        prefix: First 8 characters of the key for identification (e.g., "sk_live_...")
        created_at: When the key was created
        last_used_at: When the key was last used
        expires_at: Optional expiration date
        is_active: Whether the key is currently active
        permissions: JSON string of permissions/scopes (e.g., '["read:agents", "write:tasks"]')
    """

    __tablename__ = "api_keys"
    __table_args__ = {"extend_existing": True}

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", nullable=False, index=True)
    name: str = Field(max_length=100, nullable=False)
    key_hash: str = Field(max_length=64, nullable=False, unique=True, index=True)
    prefix: str = Field(max_length=20, nullable=False, index=True)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        nullable=False,
    )
    last_used_at: datetime | None = Field(default=None)
    expires_at: datetime | None = Field(default=None, index=True)
    is_active: bool = Field(default=True, nullable=False, index=True)
    permissions: str | None = Field(default=None)  # JSON string

    class Config:
        """Model configuration."""

        json_schema_extra = {
            "example": {
                "id": 1,
                "user_id": 123,
                "name": "Production Server",
                "key_hash": "a665a45920422f9d417e4867efdc4fb8a04a1f3fff1fa07e998e86f7f7a27ae3",
                "prefix": "sk_live_abc123",
                "created_at": "2024-01-15T10:30:00Z",
                "last_used_at": "2024-01-20T14:22:00Z",
                "expires_at": None,
                "is_active": True,
                "permissions": '["read:agents", "write:tasks", "read:health"]',
            }
        }
