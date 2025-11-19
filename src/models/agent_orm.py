"""Agent ORM model for database persistence.

This is a simpler ORM representation separate from the rich domain model.
The repository layer handles mapping between domain entities and ORM models.
"""

from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from sqlmodel import JSON, Column, Field

from src.models.base import BaseModel


class AgentORM(BaseModel, table=True):
    """ORM model for Agent persistence.

    Simplified representation for database storage.
    Repository layer maps between this and the domain Agent model.
    """

    __tablename__ = "agents"
    __table_args__ = {"extend_existing": True}

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    name: str = Field(max_length=200, index=True)
    description: str = Field(max_length=1000, default="")
    agent_type: str = Field(max_length=50, index=True)
    status: str = Field(max_length=20, default="inactive", index=True)
    configuration: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    version: int = Field(default=1)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
