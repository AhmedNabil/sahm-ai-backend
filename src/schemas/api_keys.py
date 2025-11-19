"""API Key schemas for API requests/responses."""

from datetime import datetime

from pydantic import BaseModel, Field


class APIKeyCreate(BaseModel):
    """Schema for creating a new API key."""

    name: str = Field(
        ..., min_length=1, max_length=255, description="API key name/description"
    )
    expires_in_days: int | None = Field(
        None, gt=0, le=365, description="Expiration in days (max 365)"
    )


class APIKeyResponse(BaseModel):
    """Schema for API key response (includes actual key only on creation)."""

    id: str = Field(..., description="API key UUID")
    key: str | None = Field(
        None, description="Full API key (only shown on creation)"
    )
    name: str = Field(..., description="API key name")
    prefix: str = Field(..., description="Key prefix for identification")
    last_used_at: datetime | None = Field(None, description="Last time key was used")
    expires_at: datetime | None = Field(None, description="Key expiration time")
    created_at: datetime = Field(..., description="Creation timestamp")

    model_config = {"from_attributes": True}


class APIKeyListResponse(BaseModel):
    """Schema for listing API keys."""

    keys: list[APIKeyResponse] = Field(..., description="List of API keys")
