"""Authentication and session schemas for API requests/responses."""

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, SecretStr


class UserCreate(BaseModel):
    """Schema for user registration."""

    email: EmailStr = Field(..., description="User email address")
    password: SecretStr = Field(
        ..., min_length=8, description="User password (min 8 characters)"
    )
    given_name: str | None = Field(None, max_length=100, description="First name")
    family_name: str | None = Field(None, max_length=100, description="Last name")
    picture: str | None = Field(
        None, max_length=500, description="Profile picture URL"
    )
    mobile: str | None = Field(
        None, max_length=20, description="Mobile phone number"
    )


class UserResponse(BaseModel):
    """Schema for user response."""

    id: int = Field(..., description="User ID")
    email: str = Field(..., description="User email")
    given_name: str | None = Field(None, description="First name")
    family_name: str | None = Field(None, description="Last name")
    picture: str | None = Field(None, description="Profile picture URL")
    mobile: str | None = Field(None, description="Mobile phone number")
    is_active: bool = Field(True, description="Whether user is active")
    created_at: datetime = Field(..., description="Account creation timestamp")


class TokenData(BaseModel):
    """Schema for JWT token data."""

    access_token: str = Field(..., description="JWT access token")
    expires_at: datetime = Field(..., description="Token expiration timestamp")


class TokenResponse(BaseModel):
    """Schema for login response with token."""

    access_token: str = Field(..., description="JWT access token")
    token_type: str = Field(default="bearer", description="Token type")
    expires_at: datetime = Field(..., description="Token expiration timestamp")


class SessionResponse(BaseModel):
    """Schema for session response."""

    session_id: str = Field(..., description="Unique session ID (UUID)")
    name: str = Field(..., description="Session name/title")
    token: TokenData | None = Field(
        None, description="Session access token (for guest sessions)"
    )
