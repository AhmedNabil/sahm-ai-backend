"""Tests for authentication endpoints.

This module tests user registration, login, token refresh, and user profile endpoints.
"""

import pytest
from datetime import datetime, timedelta
from fastapi import status
from httpx import AsyncClient

from src.main import app
from src.utils.auth import create_access_token, verify_token


@pytest.mark.asyncio
class TestAuthRegistration:
    """Tests for user registration endpoint."""

    async def test_register_user_success(self, async_client: AsyncClient):
        """Test successful user registration."""
        response = await async_client.post(
            "/api/v1/auth/register",
            json={
                "email": f"test_{datetime.utcnow().timestamp()}@example.com",
                "password": "SecurePassword123!",
                "given_name": "Test",
                "family_name": "User",
            },
        )

        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert "token_type" in data
        assert data["token_type"] == "bearer"

    async def test_register_user_duplicate_email(self, async_client: AsyncClient):
        """Test registration with duplicate email."""
        email = f"duplicate_{datetime.utcnow().timestamp()}@example.com"

        # First registration
        await async_client.post(
            "/api/v1/auth/register",
            json={
                "email": email,
                "password": "SecurePassword123!",
                "given_name": "Test",
                "family_name": "User",
            },
        )

        # Second registration with same email
        response = await async_client.post(
            "/api/v1/auth/register",
            json={
                "email": email,
                "password": "SecurePassword123!",
                "given_name": "Test2",
                "family_name": "User2",
            },
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "already registered" in response.json()["detail"].lower()

    async def test_register_user_weak_password(self, async_client: AsyncClient):
        """Test registration with weak password."""
        response = await async_client.post(
            "/api/v1/auth/register",
            json={
                "email": f"test_{datetime.utcnow().timestamp()}@example.com",
                "password": "weak",
                "given_name": "Test",
                "family_name": "User",
            },
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    async def test_register_user_invalid_email(self, async_client: AsyncClient):
        """Test registration with invalid email format."""
        response = await async_client.post(
            "/api/v1/auth/register",
            json={
                "email": "not-an-email",
                "password": "SecurePassword123!",
                "given_name": "Test",
                "family_name": "User",
            },
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    async def test_register_user_missing_fields(self, async_client: AsyncClient):
        """Test registration with missing required fields."""
        response = await async_client.post(
            "/api/v1/auth/register",
            json={
                "email": f"test_{datetime.utcnow().timestamp()}@example.com",
                # Missing password and names
            },
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


@pytest.mark.asyncio
class TestAuthLogin:
    """Tests for user login endpoint."""

    async def test_login_success(self, async_client: AsyncClient):
        """Test successful login."""
        email = f"login_test_{datetime.utcnow().timestamp()}@example.com"
        password = "SecurePassword123!"

        # Register user first
        await async_client.post(
            "/api/v1/auth/register",
            json={
                "email": email,
                "password": password,
                "given_name": "Test",
                "family_name": "User",
            },
        )

        # Login
        response = await async_client.post(
            "/api/v1/auth/login",
            json={
                "email": email,
                "password": password,
            },
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert "token_type" in data
        assert data["token_type"] == "bearer"

    async def test_login_wrong_password(self, async_client: AsyncClient):
        """Test login with wrong password."""
        email = f"wrong_pwd_{datetime.utcnow().timestamp()}@example.com"

        # Register user
        await async_client.post(
            "/api/v1/auth/register",
            json={
                "email": email,
                "password": "CorrectPassword123!",
                "given_name": "Test",
                "family_name": "User",
            },
        )

        # Login with wrong password
        response = await async_client.post(
            "/api/v1/auth/login",
            json={
                "email": email,
                "password": "WrongPassword123!",
            },
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    async def test_login_nonexistent_user(self, async_client: AsyncClient):
        """Test login with non-existent user."""
        response = await async_client.post(
            "/api/v1/auth/login",
            json={
                "email": f"nonexistent_{datetime.utcnow().timestamp()}@example.com",
                "password": "SomePassword123!",
            },
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    async def test_login_missing_credentials(self, async_client: AsyncClient):
        """Test login with missing credentials."""
        response = await async_client.post(
            "/api/v1/auth/login",
            json={
                "email": "test@example.com",
                # Missing password
            },
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


@pytest.mark.asyncio
class TestAuthTokenRefresh:
    """Tests for token refresh endpoint."""

    async def test_refresh_token_success(self, async_client: AsyncClient):
        """Test successful token refresh."""
        email = f"refresh_test_{datetime.utcnow().timestamp()}@example.com"

        # Register and get tokens
        register_response = await async_client.post(
            "/api/v1/auth/register",
            json={
                "email": email,
                "password": "SecurePassword123!",
                "given_name": "Test",
                "family_name": "User",
            },
        )

        refresh_token = register_response.json()["refresh_token"]

        # Refresh token
        response = await async_client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": refresh_token},
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "access_token" in data
        assert "token_type" in data

    async def test_refresh_token_invalid(self, async_client: AsyncClient):
        """Test refresh with invalid token."""
        response = await async_client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": "invalid_token_here"},
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    async def test_refresh_token_expired(self, async_client: AsyncClient):
        """Test refresh with expired token."""
        # Create expired token
        expired_token = create_access_token(
            data={"sub": "test@example.com"},
            expires_delta=timedelta(seconds=-1),  # Expired 1 second ago
        )

        response = await async_client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": expired_token},
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.asyncio
class TestAuthUserProfile:
    """Tests for user profile endpoint."""

    async def test_get_current_user_success(self, async_client: AsyncClient):
        """Test getting current user profile."""
        email = f"profile_test_{datetime.utcnow().timestamp()}@example.com"

        # Register user
        register_response = await async_client.post(
            "/api/v1/auth/register",
            json={
                "email": email,
                "password": "SecurePassword123!",
                "given_name": "Test",
                "family_name": "User",
            },
        )

        access_token = register_response.json()["access_token"]

        # Get profile
        response = await async_client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {access_token}"},
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["email"] == email
        assert data["given_name"] == "Test"
        assert data["family_name"] == "User"
        assert "id" in data
        assert "created_at" in data

    async def test_get_current_user_no_token(self, async_client: AsyncClient):
        """Test getting profile without token."""
        response = await async_client.get("/api/v1/auth/me")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    async def test_get_current_user_invalid_token(self, async_client: AsyncClient):
        """Test getting profile with invalid token."""
        response = await async_client.get(
            "/api/v1/auth/me",
            headers={"Authorization": "Bearer invalid_token"},
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    async def test_get_current_user_expired_token(self, async_client: AsyncClient):
        """Test getting profile with expired token."""
        expired_token = create_access_token(
            data={"sub": "test@example.com"}, expires_delta=timedelta(seconds=-1)
        )

        response = await async_client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {expired_token}"},
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.asyncio
class TestAuthEdgeCases:
    """Tests for edge cases and security scenarios."""

    async def test_sql_injection_attempt(self, async_client: AsyncClient):
        """Test SQL injection attempt in email field."""
        response = await async_client.post(
            "/api/v1/auth/login",
            json={
                "email": "admin' OR '1'='1",
                "password": "anything",
            },
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    async def test_xss_attempt_in_name(self, async_client: AsyncClient):
        """Test XSS attempt in name fields."""
        response = await async_client.post(
            "/api/v1/auth/register",
            json={
                "email": f"xss_test_{datetime.utcnow().timestamp()}@example.com",
                "password": "SecurePassword123!",
                "given_name": "<script>alert('xss')</script>",
                "family_name": "User",
            },
        )

        # Should either sanitize or reject
        assert response.status_code in [
            status.HTTP_201_CREATED,
            status.HTTP_400_BAD_REQUEST,
        ]

    async def test_rate_limiting_registration(self, async_client: AsyncClient):
        """Test rate limiting on registration endpoint."""
        # This test depends on rate limit configuration
        # Adjust the number of requests based on your rate limit
        responses = []
        for i in range(110):  # Assuming 100/minute limit
            response = await async_client.post(
                "/api/v1/auth/register",
                json={
                    "email": f"rate_test_{i}_{datetime.utcnow().timestamp()}@example.com",
                    "password": "SecurePassword123!",
                    "given_name": "Test",
                    "family_name": "User",
                },
            )
            responses.append(response.status_code)

        # At least one should be rate limited
        assert status.HTTP_429_TOO_MANY_REQUESTS in responses

    async def test_concurrent_registration_same_email(self, async_client: AsyncClient):
        """Test concurrent registrations with same email."""
        import asyncio

        email = f"concurrent_{datetime.utcnow().timestamp()}@example.com"

        async def register():
            return await async_client.post(
                "/api/v1/auth/register",
                json={
                    "email": email,
                    "password": "SecurePassword123!",
                    "given_name": "Test",
                    "family_name": "User",
                },
            )

        # Fire 3 concurrent requests
        results = await asyncio.gather(
            register(), register(), register(), return_exceptions=True
        )

        # Only one should succeed
        success_count = sum(
            1
            for r in results
            if not isinstance(r, Exception) and r.status_code == status.HTTP_201_CREATED
        )
        assert success_count == 1
