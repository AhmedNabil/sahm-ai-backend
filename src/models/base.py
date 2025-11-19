"""Base models and common imports for all models."""

from datetime import datetime

from sqlmodel import Field, SQLModel


class BaseModel(SQLModel):
    """Base model with common fields."""

    __abstract__ = True  # Don't create a table for this base class

    created_at: datetime = Field(default_factory=datetime.utcnow)
