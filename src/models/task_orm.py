"""Task ORM model for database persistence."""

from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from sqlmodel import JSON, Column, Field

from src.models.base import BaseModel


class TaskORM(BaseModel, table=True):
    """ORM model for Task persistence."""

    __tablename__ = "tasks"
    __table_args__ = {"extend_existing": True}

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    name: str = Field(max_length=200)
    description: str = Field(max_length=1000, default="")
    agent_id: UUID | None = Field(default=None, index=True)
    status: str = Field(max_length=20, default="pending", index=True)
    priority: int = Field(default=2)  # Priority.NORMAL = 2
    task_metadata: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    result: dict[str, Any] | None = Field(default=None, sa_column=Column(JSON))
    version: int = Field(default=1)
    started_at: datetime | None = Field(default=None)
    completed_at: datetime | None = Field(default=None)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
