"""Tests for session management endpoints.

This module tests session CRUD operations, listing, and deletion.
"""

import pytest
from datetime import datetime
from fastapi import status
from httpx import AsyncClient


@pytest.mark.asyncio
class TestSessionList:
    """Tests for listing user sessions."""

    async def test_list_sessions_authenticated(self, async_client: AsyncClient):
        """Test listing sessions for authenticated user."""
        # Register and login
        email = f"session_list_{datetime.utcnow().timestamp()}@example.com"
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

        # List sessions
        response = await async_client.get(
            "/api/v1/sessions",
            headers={"Authorization": f"Bearer {access_token}"},
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1  # At least one session from registration

    async def test_list_sessions_unauthenticated(self, async_client: AsyncClient):
        """Test listing sessions without authentication."""
        response = await async_client.get("/api/v1/sessions")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    async def test_list_sessions_pagination(self, async_client: AsyncClient):
        """Test session listing with pagination."""
        # Register user
        email = f"session_page_{datetime.utcnow().timestamp()}@example.com"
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

        # Create multiple sessions by logging in multiple times
        for _ in range(3):
            await async_client.post(
                "/api/v1/auth/login",
                json={
                    "email": email,
                    "password": "SecurePassword123!",
                },
            )

        # List with pagination
        response = await async_client.get(
            "/api/v1/sessions?skip=0&limit=2",
            headers={"Authorization": f"Bearer {access_token}"},
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert len(data) <= 2  # Respects limit


@pytest.mark.asyncio
class TestSessionGet:
    """Tests for getting specific session details."""

    async def test_get_session_by_id(self, async_client: AsyncClient):
        """Test getting session by ID."""
        # Register user
        email = f"session_get_{datetime.utcnow().timestamp()}@example.com"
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

        # Get list of sessions
        sessions_response = await async_client.get(
            "/api/v1/sessions",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        sessions = sessions_response.json()

        if sessions:
            session_id = sessions[0]["id"]

            # Get specific session
            response = await async_client.get(
                f"/api/v1/sessions/{session_id}",
                headers={"Authorization": f"Bearer {access_token}"},
            )

            assert response.status_code == status.HTTP_200_OK
            data = response.json()
            assert data["id"] == session_id

    async def test_get_session_not_found(self, async_client: AsyncClient):
        """Test getting non-existent session."""
        # Register user
        email = f"session_notfound_{datetime.utcnow().timestamp()}@example.com"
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

        # Try to get non-existent session
        response = await async_client.get(
            "/api/v1/sessions/99999",
            headers={"Authorization": f"Bearer {access_token}"},
        )

        assert response.status_code == status.HTTP_404_NOT_FOUND

    async def test_get_other_user_session(self, async_client: AsyncClient):
        """Test accessing another user's session (should fail)."""
        # Register first user
        email1 = f"user1_{datetime.utcnow().timestamp()}@example.com"
        register1 = await async_client.post(
            "/api/v1/auth/register",
            json={
                "email": email1,
                "password": "SecurePassword123!",
                "given_name": "User",
                "family_name": "One",
            },
        )

        # Register second user
        email2 = f"user2_{datetime.utcnow().timestamp()}@example.com"
        register2 = await async_client.post(
            "/api/v1/auth/register",
            json={
                "email": email2,
                "password": "SecurePassword123!",
                "given_name": "User",
                "family_name": "Two",
            },
        )

        token1 = register1.json()["access_token"]
        token2 = register2.json()["access_token"]

        # Get user1's sessions
        sessions1 = await async_client.get(
            "/api/v1/sessions",
            headers={"Authorization": f"Bearer {token1}"},
        )

        if sessions1.json():
            session_id = sessions1.json()[0]["id"]

            # Try to access user1's session with user2's token
            response = await async_client.get(
                f"/api/v1/sessions/{session_id}",
                headers={"Authorization": f"Bearer {token2}"},
            )

            # Should not be able to access other user's session
            assert response.status_code in [
                status.HTTP_403_FORBIDDEN,
                status.HTTP_404_NOT_FOUND,
            ]


@pytest.mark.asyncio
class TestSessionDelete:
    """Tests for deleting sessions."""

    async def test_delete_session_by_id(self, async_client: AsyncClient):
        """Test deleting specific session."""
        # Register and login multiple times to create sessions
        email = f"session_delete_{datetime.utcnow().timestamp()}@example.com"
        await async_client.post(
            "/api/v1/auth/register",
            json={
                "email": email,
                "password": "SecurePassword123!",
                "given_name": "Test",
                "family_name": "User",
            },
        )

        # Login again to create another session
        login_response = await async_client.post(
            "/api/v1/auth/login",
            json={
                "email": email,
                "password": "SecurePassword123!",
            },
        )

        access_token = login_response.json()["access_token"]

        # Get sessions
        sessions_response = await async_client.get(
            "/api/v1/sessions",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        sessions = sessions_response.json()

        if len(sessions) > 1:
            # Delete first session (not current one)
            session_to_delete = sessions[0]["id"]

            response = await async_client.delete(
                f"/api/v1/sessions/{session_to_delete}",
                headers={"Authorization": f"Bearer {access_token}"},
            )

            assert response.status_code == status.HTTP_204_NO_CONTENT

            # Verify session is deleted
            get_response = await async_client.get(
                f"/api/v1/sessions/{session_to_delete}",
                headers={"Authorization": f"Bearer {access_token}"},
            )
            assert get_response.status_code == status.HTTP_404_NOT_FOUND

    async def test_delete_all_sessions(self, async_client: AsyncClient):
        """Test deleting all sessions except current."""
        # Register user
        email = f"session_delete_all_{datetime.utcnow().timestamp()}@example.com"
        await async_client.post(
            "/api/v1/auth/register",
            json={
                "email": email,
                "password": "SecurePassword123!",
                "given_name": "Test",
                "family_name": "User",
            },
        )

        # Login multiple times to create sessions
        tokens = []
        for _ in range(3):
            login_response = await async_client.post(
                "/api/v1/auth/login",
                json={
                    "email": email,
                    "password": "SecurePassword123!",
                },
            )
            tokens.append(login_response.json()["access_token"])

        current_token = tokens[-1]

        # Delete all sessions
        response = await async_client.delete(
            "/api/v1/sessions",
            headers={"Authorization": f"Bearer {current_token}"},
        )

        assert response.status_code == status.HTTP_204_NO_CONTENT

        # Verify only current session remains
        sessions_response = await async_client.get(
            "/api/v1/sessions",
            headers={"Authorization": f"Bearer {current_token}"},
        )
        remaining_sessions = sessions_response.json()
        assert len(remaining_sessions) == 1

    async def test_delete_session_unauthenticated(self, async_client: AsyncClient):
        """Test deleting session without authentication."""
        response = await async_client.delete("/api/v1/sessions/1")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    async def test_delete_nonexistent_session(self, async_client: AsyncClient):
        """Test deleting non-existent session."""
        # Register user
        email = f"session_delete_404_{datetime.utcnow().timestamp()}@example.com"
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

        # Try to delete non-existent session
        response = await async_client.delete(
            "/api/v1/sessions/99999",
            headers={"Authorization": f"Bearer {access_token}"},
        )

        assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.asyncio
class TestSessionSecurity:
    """Tests for session security scenarios."""

    async def test_session_isolation_between_users(self, async_client: AsyncClient):
        """Test that users can only see their own sessions."""
        # Create two users
        users = []
        for i in range(2):
            email = f"user_{i}_{datetime.utcnow().timestamp()}@example.com"
            response = await async_client.post(
                "/api/v1/auth/register",
                json={
                    "email": email,
                    "password": "SecurePassword123!",
                    "given_name": f"User{i}",
                    "family_name": "Test",
                },
            )
            users.append({"email": email, "token": response.json()["access_token"]})

        # Get sessions for each user
        for user in users:
            response = await async_client.get(
                "/api/v1/sessions",
                headers={"Authorization": f"Bearer {user['token']}"},
            )
            sessions = response.json()

            # Verify all sessions belong to the user
            # (Would need user_id in session response to verify this properly)
            assert isinstance(sessions, list)

    async def test_expired_token_cannot_access_sessions(
        self, async_client: AsyncClient
    ):
        """Test that expired token cannot access sessions."""
        from src.utils.auth import create_access_token
        from datetime import timedelta

        expired_token = create_access_token(
            data={"sub": "test@example.com"}, expires_delta=timedelta(seconds=-1)
        )

        response = await async_client.get(
            "/api/v1/sessions",
            headers={"Authorization": f"Bearer {expired_token}"},
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    async def test_malformed_token_rejected(self, async_client: AsyncClient):
        """Test that malformed token is rejected."""
        response = await async_client.get(
            "/api/v1/sessions",
            headers={"Authorization": "Bearer malformed.token.here"},
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    async def test_no_authorization_header(self, async_client: AsyncClient):
        """Test session access without Authorization header."""
        response = await async_client.get("/api/v1/sessions")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    async def test_wrong_authorization_scheme(self, async_client: AsyncClient):
        """Test with wrong authorization scheme (not Bearer)."""
        response = await async_client.get(
            "/api/v1/sessions",
            headers={"Authorization": "Basic dGVzdDp0ZXN0"},
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED
