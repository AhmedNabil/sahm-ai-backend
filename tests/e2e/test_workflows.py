"""End-to-end tests for complete user workflows."""

import pytest
from fastapi.testclient import TestClient


class TestUserAuthWorkflow:
    """Test complete authentication workflows."""

    def test_register_login_workflow(
        self,
        client: TestClient,
        test_user_credentials: dict,
    ):
        """Test user registration and login flow.

        Steps:
            1. Register new user
            2. Login with credentials
            3. Access protected endpoint with token
        """
        # Step 1: Register
        register_response = client.post(
            "/api/v1/auth/register",
            json={
                "email": test_user_credentials["email"],
                "password": test_user_credentials["password"],
                "username": test_user_credentials["username"],
            },
        )
        assert register_response.status_code == 201
        user_data = register_response.json()
        assert user_data["email"] == test_user_credentials["email"]
        assert "id" in user_data

        # Step 2: Login
        login_response = client.post(
            "/api/v1/auth/login",
            data={
                "username": test_user_credentials["email"],
                "password": test_user_credentials["password"],
            },
        )
        assert login_response.status_code == 200
        token_data = login_response.json()
        assert "access_token" in token_data
        assert token_data["token_type"] == "bearer"

        # Step 3: Access protected endpoint
        headers = {"Authorization": f"Bearer {token_data['access_token']}"}
        me_response = client.get("/api/v1/auth/me", headers=headers)
        assert me_response.status_code == 200
        me_data = me_response.json()
        assert me_data["email"] == test_user_credentials["email"]

    def test_login_with_invalid_credentials(
        self,
        client: TestClient,
    ):
        """Test login fails with invalid credentials."""
        login_response = client.post(
            "/api/v1/auth/login",
            data={
                "username": "nonexistent@example.com",
                "password": "WrongPassword123!",
            },
        )
        assert login_response.status_code == 401

    def test_access_protected_without_token(self, client: TestClient):
        """Test accessing protected endpoint without token fails."""
        response = client.get("/api/v1/auth/me")
        assert response.status_code == 401


class TestAgentWorkflow:
    """Test complete agent creation and interaction workflows."""

    @pytest.fixture(name="authenticated_client")
    def authenticated_client_fixture(
        self,
        client: TestClient,
        test_user_credentials: dict,
    ):
        """Create an authenticated test client."""
        # Register user
        client.post(
            "/api/v1/auth/register",
            json={
                "email": test_user_credentials["email"],
                "password": test_user_credentials["password"],
                "username": test_user_credentials["username"],
            },
        )

        # Login
        login_response = client.post(
            "/api/v1/auth/login",
            data={
                "username": test_user_credentials["email"],
                "password": test_user_credentials["password"],
            },
        )
        token = login_response.json()["access_token"]

        # Add auth header to client
        client.headers = {"Authorization": f"Bearer {token}"}
        return client

    def test_create_list_agents(self, authenticated_client: TestClient):
        """Test creating and listing agents.

        Steps:
            1. Create a new agent
            2. List agents and verify the created agent is present
            3. Get specific agent by ID
        """
        # Step 1: Create agent
        create_response = authenticated_client.post(
            "/api/v1/agents",
            json={
                "name": "Test Agent",
                "agent_type": "research",
                "description": "A test research agent",
            },
        )
        assert create_response.status_code == 201
        agent_data = create_response.json()
        assert agent_data["name"] == "Test Agent"
        assert agent_data["agent_type"] == "research"
        agent_id = agent_data["id"]

        # Step 2: List agents
        list_response = authenticated_client.get("/api/v1/agents")
        assert list_response.status_code == 200
        agents_list = list_response.json()
        assert len(agents_list) > 0
        assert any(agent["id"] == agent_id for agent in agents_list)

        # Step 3: Get specific agent
        get_response = authenticated_client.get(f"/api/v1/agents/{agent_id}")
        assert get_response.status_code == 200
        specific_agent = get_response.json()
        assert specific_agent["id"] == agent_id
        assert specific_agent["name"] == "Test Agent"

    def test_agent_chat_workflow(self, authenticated_client: TestClient):
        """Test complete chat workflow with an agent.

        Steps:
            1. Create session
            2. Create agent
            3. Send chat message
            4. Verify response
        """
        # Step 1: Create session
        session_response = authenticated_client.post(
            "/api/v1/sessions",
            json={"name": "Test Session"},
        )
        assert session_response.status_code == 201
        session_data = session_response.json()
        session_id = session_data["id"]

        # Step 2: Create agent
        agent_response = authenticated_client.post(
            "/api/v1/agents",
            json={
                "name": "Chat Agent",
                "agent_type": "assistant",
            },
        )
        assert agent_response.status_code == 201
        agent_data = agent_response.json()
        agent_id = agent_data["id"]

        # Step 3: Send chat message
        chat_response = authenticated_client.post(
            "/api/v1/agents/chat",
            json={
                "agent_id": agent_id,
                "session_id": session_id,
                "message": "Hello, test message",
            },
        )
        assert chat_response.status_code == 200
        chat_data = chat_response.json()
        assert "response" in chat_data
        assert chat_data["session_id"] == session_id

    def test_update_delete_agent(self, authenticated_client: TestClient):
        """Test updating and deleting an agent.

        Steps:
            1. Create agent
            2. Update agent details
            3. Delete agent
            4. Verify agent is gone
        """
        # Step 1: Create agent
        create_response = authenticated_client.post(
            "/api/v1/agents",
            json={"name": "Temp Agent", "agent_type": "assistant"},
        )
        assert create_response.status_code == 201
        agent_id = create_response.json()["id"]

        # Step 2: Update agent
        update_response = authenticated_client.put(
            f"/api/v1/agents/{agent_id}",
            json={"name": "Updated Agent", "description": "Updated description"},
        )
        assert update_response.status_code == 200
        updated_agent = update_response.json()
        assert updated_agent["name"] == "Updated Agent"

        # Step 3: Delete agent
        delete_response = authenticated_client.delete(f"/api/v1/agents/{agent_id}")
        assert delete_response.status_code == 204

        # Step 4: Verify deletion
        get_response = authenticated_client.get(f"/api/v1/agents/{agent_id}")
        assert get_response.status_code == 404


class TestTaskWorkflow:
    """Test complete task execution workflows."""

    @pytest.fixture(name="authenticated_client")
    def authenticated_client_fixture(
        self,
        client: TestClient,
        test_user_credentials: dict,
    ):
        """Create an authenticated test client."""
        client.post(
            "/api/v1/auth/register",
            json={
                "email": test_user_credentials["email"],
                "password": test_user_credentials["password"],
                "username": test_user_credentials["username"],
            },
        )
        login_response = client.post(
            "/api/v1/auth/login",
            data={
                "username": test_user_credentials["email"],
                "password": test_user_credentials["password"],
            },
        )
        token = login_response.json()["access_token"]
        client.headers = {"Authorization": f"Bearer {token}"}
        return client

    def test_create_execute_task(self, authenticated_client: TestClient):
        """Test creating and executing a task.

        Steps:
            1. Create agent
            2. Create task
            3. Execute task
            4. Check task status
        """
        # Step 1: Create agent
        agent_response = authenticated_client.post(
            "/api/v1/agents",
            json={"name": "Task Agent", "agent_type": "executor"},
        )
        agent_id = agent_response.json()["id"]

        # Step 2: Create task
        task_response = authenticated_client.post(
            "/api/v1/tasks",
            json={
                "agent_id": agent_id,
                "title": "Test Task",
                "description": "Execute this test task",
            },
        )
        assert task_response.status_code == 201
        task_data = task_response.json()
        task_id = task_data["id"]

        # Step 3: Execute task
        execute_response = authenticated_client.post(f"/api/v1/tasks/{task_id}/execute")
        assert execute_response.status_code in [200, 202]

        # Step 4: Check task status
        status_response = authenticated_client.get(f"/api/v1/tasks/{task_id}")
        assert status_response.status_code == 200
        status_data = status_response.json()
        assert status_data["id"] == task_id


class TestAPIKeyWorkflow:
    """Test API key authentication workflows."""

    @pytest.fixture(name="authenticated_client")
    def authenticated_client_fixture(
        self,
        client: TestClient,
        test_user_credentials: dict,
    ):
        """Create an authenticated test client."""
        client.post(
            "/api/v1/auth/register",
            json={
                "email": test_user_credentials["email"],
                "password": test_user_credentials["password"],
                "username": test_user_credentials["username"],
            },
        )
        login_response = client.post(
            "/api/v1/auth/login",
            data={
                "username": test_user_credentials["email"],
                "password": test_user_credentials["password"],
            },
        )
        token = login_response.json()["access_token"]
        client.headers = {"Authorization": f"Bearer {token}"}
        return client

    def test_create_and_use_api_key(self, authenticated_client: TestClient):
        """Test creating an API key and using it for authentication.

        Steps:
            1. Create API key
            2. Use API key to access protected endpoint
            3. List user's API keys
            4. Deactivate API key
        """
        # Step 1: Create API key
        create_response = authenticated_client.post(
            "/api/v1/auth/api-keys",
            json={"name": "Test API Key"},
        )
        assert create_response.status_code == 201
        key_data = create_response.json()
        assert "api_key" in key_data
        assert "id" in key_data
        api_key = key_data["api_key"]
        key_id = key_data["id"]

        # Step 2: Use API key for authentication
        client = authenticated_client
        client.headers = {"X-API-Key": api_key}
        health_response = client.get("/api/v1/health")
        assert health_response.status_code == 200

        # Step 3: List API keys (restore JWT auth)
        login_response = client.post(
            "/api/v1/auth/login",
            data={
                "username": "test@example.com",
                "password": "TestPassword123!",
            },
        )
        token = login_response.json()["access_token"]
        client.headers = {"Authorization": f"Bearer {token}"}

        list_response = client.get("/api/v1/auth/api-keys")
        assert list_response.status_code == 200
        keys_list = list_response.json()
        assert len(keys_list) > 0
        assert any(key["id"] == key_id for key in keys_list)

        # Step 4: Deactivate API key
        deactivate_response = client.delete(f"/api/v1/auth/api-keys/{key_id}")
        assert deactivate_response.status_code == 204

        # Verify API key no longer works
        client.headers = {"X-API-Key": api_key}
        failed_response = client.get("/api/v1/health")
        assert failed_response.status_code == 401
