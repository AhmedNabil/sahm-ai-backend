"""Unit tests for agent endpoints."""

from fastapi import status


class TestAgentEndpoints:
    """Tests for agent CRUD endpoints."""

    def test_create_agent(self, test_app, sample_agent_data, auth_headers):
        """Test creating a new agent."""
        response = test_app.post(
            "/api/v1/agents", json=sample_agent_data, headers=auth_headers
        )

        assert response.status_code == status.HTTP_201_CREATED

        data = response.json()
        assert data["name"] == sample_agent_data["name"]
        assert data["description"] == sample_agent_data["description"]
        assert data["agent_type"] == sample_agent_data["agent_type"]
        assert data["status"] == "active"
        assert "id" in data
        assert "created_at" in data
        assert "updated_at" in data

    def test_create_agent_with_config(self, test_app, auth_headers):
        """Test creating agent with custom configuration."""
        agent_data = {
            "name": "Config Agent",
            "description": "Agent with config",
            "agent_type": "task",
            "config": {
                "model": "gpt-4",
                "temperature": 0.5,
                "max_tokens": 2000,
            },
        }

        response = test_app.post("/api/v1/agents", json=agent_data)

        assert response.status_code == status.HTTP_201_CREATED

        data = response.json()
        assert data["config"] == agent_data["config"]

    def test_create_agent_validation_error(self, test_app):
        """Test creating agent with invalid data."""
        invalid_data = {
            "name": "",  # Empty name should fail
            "description": "Test",
        }

        response = test_app.post("/api/v1/agents", json=invalid_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_create_agent_missing_required_fields(self, test_app):
        """Test creating agent without required fields."""
        invalid_data = {
            "name": "Test Agent",
            # Missing description
        }

        response = test_app.post("/api/v1/agents", json=invalid_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_list_agents_empty(self, test_app):
        """Test listing agents when none exist."""
        response = test_app.get("/api/v1/agents")

        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert data["items"] == []
        assert data["total"] == 0
        assert data["page"] == 1
        assert data["has_more"] is False

    def test_list_agents(self, test_app, sample_agent_data):
        """Test listing agents."""
        # Create some agents first
        test_app.post("/api/v1/agents", json=sample_agent_data)
        test_app.post("/api/v1/agents", json={**sample_agent_data, "name": "Agent 2"})

        response = test_app.get("/api/v1/agents")

        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert len(data["items"]) == 2
        assert data["total"] == 2
        assert data["page"] == 1
        assert data["has_more"] is False

    def test_list_agents_pagination(self, test_app, sample_agent_data):
        """Test agent list pagination."""
        # Create 3 agents
        for i in range(3):
            test_app.post(
                "/api/v1/agents", json={**sample_agent_data, "name": f"Agent {i}"}
            )

        # Get page 1 with page_size=2
        response = test_app.get("/api/v1/agents?page=1&page_size=2")

        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert len(data["items"]) == 2
        assert data["total"] == 3
        assert data["page"] == 1
        assert data["page_size"] == 2
        assert data["has_more"] is True

        # Get page 2
        response = test_app.get("/api/v1/agents?page=2&page_size=2")
        data = response.json()
        assert len(data["items"]) == 1
        assert data["has_more"] is False

    def test_list_agents_filter_by_status(self, test_app, sample_agent_data):
        """Test filtering agents by status."""
        # Create agents
        test_app.post("/api/v1/agents", json=sample_agent_data)

        response = test_app.get("/api/v1/agents?status=active")

        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert all(agent["status"] == "active" for agent in data["items"])

    def test_list_agents_filter_by_type(self, test_app, sample_agent_data):
        """Test filtering agents by type."""
        # Create agents with different types
        test_app.post(
            "/api/v1/agents", json={**sample_agent_data, "agent_type": "chat"}
        )
        test_app.post(
            "/api/v1/agents",
            json={**sample_agent_data, "name": "Task Agent", "agent_type": "task"},
        )

        response = test_app.get("/api/v1/agents?agent_type=chat")

        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert len(data["items"]) == 1
        assert data["items"][0]["agent_type"] == "chat"

    def test_get_agent(self, test_app, sample_agent_data):
        """Test getting a specific agent."""
        # Create an agent first
        create_response = test_app.post("/api/v1/agents", json=sample_agent_data)
        agent_id = create_response.json()["id"]

        response = test_app.get(f"/api/v1/agents/{agent_id}")

        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert data["id"] == agent_id
        assert data["name"] == sample_agent_data["name"]

    def test_get_agent_not_found(self, test_app):
        """Test getting non-existent agent."""
        fake_id = "00000000-0000-0000-0000-000000000000"
        response = test_app.get(f"/api/v1/agents/{fake_id}")

        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_update_agent(self, test_app, sample_agent_data):
        """Test updating an agent."""
        # Create an agent first
        create_response = test_app.post("/api/v1/agents", json=sample_agent_data)
        agent_id = create_response.json()["id"]

        # Update the agent
        update_data = {
            "name": "Updated Agent",
            "status": "inactive",
        }

        response = test_app.put(f"/api/v1/agents/{agent_id}", json=update_data)

        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert data["name"] == "Updated Agent"
        assert data["status"] == "inactive"
        assert data["description"] == sample_agent_data["description"]  # Unchanged

    def test_update_agent_partial(self, test_app, sample_agent_data):
        """Test partial update of agent."""
        # Create an agent first
        create_response = test_app.post("/api/v1/agents", json=sample_agent_data)
        agent_id = create_response.json()["id"]
        original_name = create_response.json()["name"]

        # Update only description
        update_data = {"description": "Updated description"}

        response = test_app.put(f"/api/v1/agents/{agent_id}", json=update_data)

        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert data["description"] == "Updated description"
        assert data["name"] == original_name  # Unchanged

    def test_update_agent_not_found(self, test_app):
        """Test updating non-existent agent."""
        fake_id = "00000000-0000-0000-0000-000000000000"
        update_data = {"name": "Updated"}

        response = test_app.put(f"/api/v1/agents/{fake_id}", json=update_data)

        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_delete_agent(self, test_app, sample_agent_data):
        """Test deleting an agent."""
        # Create an agent first
        create_response = test_app.post("/api/v1/agents", json=sample_agent_data)
        agent_id = create_response.json()["id"]

        # Delete the agent
        response = test_app.delete(f"/api/v1/agents/{agent_id}")

        assert response.status_code == status.HTTP_204_NO_CONTENT

        # Verify agent is deleted
        get_response = test_app.get(f"/api/v1/agents/{agent_id}")
        assert get_response.status_code == status.HTTP_404_NOT_FOUND

    def test_delete_agent_not_found(self, test_app):
        """Test deleting non-existent agent."""
        fake_id = "00000000-0000-0000-0000-000000000000"
        response = test_app.delete(f"/api/v1/agents/{fake_id}")

        assert response.status_code == status.HTTP_404_NOT_FOUND
