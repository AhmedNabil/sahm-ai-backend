"""Session model for managing user chat sessions."""

from datetime import datetime

from sqlmodel import Field

from src.models.base import BaseModel


class Session(BaseModel, table=True):
    """Session model for chat conversations.

    Each session represents an isolated chat conversation.
    Sessions can be associated with a user or anonymous (guest).

    Inherits created_at from BaseModel.
    """

    __tablename__ = "sessions"
    __table_args__ = {"extend_existing": True}

    id: str = Field(primary_key=True, max_length=36)  # UUID string
    user_id: int | None = Field(default=None, foreign_key="users.id", index=True)
    name: str = Field(default="New Conversation", max_length=255)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
