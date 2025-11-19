"""Unit tests for task endpoints."""

from fastapi import status


class TestTaskEndpoints:
    """Tests for task CRUD endpoints."""

    def test_create_task(self, test_app, sample_task_data):
        """Test creating a new task."""
        response = test_app.post("/api/v1/tasks", json=sample_task_data)

        assert response.status_code == status.HTTP_201_CREATED

        data = response.json()
        assert data["title"] == sample_task_data["title"]
        assert data["description"] == sample_task_data["description"]
        assert data["priority"] == sample_task_data["priority"]
        assert data["status"] == "pending"
        assert "id" in data
        assert "created_at" in data
        assert "updated_at" in data

    def test_create_task_minimal(self, test_app):
        """Test creating task with minimal data."""
        task_data = {
            "title": "Minimal Task",
        }

        response = test_app.post("/api/v1/tasks", json=task_data)

        assert response.status_code == status.HTTP_201_CREATED

        data = response.json()
        assert data["title"] == "Minimal Task"
        assert data["status"] == "pending"
        assert data["priority"] == "normal"  # Priority as lowercase string

    def test_create_task_with_agent(
        self, test_app, sample_agent_data, sample_task_data
    ):
        """Test creating task assigned to an agent."""
        # Create an agent first
        agent_response = test_app.post("/api/v1/agents", json=sample_agent_data)
        agent_id = agent_response.json()["id"]

        # Create task with agent_id
        task_data = {**sample_task_data, "agent_id": agent_id}

        response = test_app.post("/api/v1/tasks", json=task_data)

        assert response.status_code == status.HTTP_201_CREATED

        data = response.json()
        assert data["agent_id"] == agent_id

    def test_create_task_validation_error(self, test_app):
        """Test creating task with invalid data."""
        invalid_data = {
            "title": "",  # Empty title should fail
        }

        response = test_app.post("/api/v1/tasks", json=invalid_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_list_tasks_empty(self, test_app):
        """Test listing tasks when none exist."""
        response = test_app.get("/api/v1/tasks")

        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert data["items"] == []
        assert data["total"] == 0
        assert data["page"] == 1
        assert data["has_more"] is False

    def test_list_tasks(self, test_app, sample_task_data):
        """Test listing tasks."""
        # Create some tasks
        test_app.post("/api/v1/tasks", json=sample_task_data)
        test_app.post("/api/v1/tasks", json={**sample_task_data, "title": "Task 2"})

        response = test_app.get("/api/v1/tasks")

        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert len(data["items"]) == 2
        assert data["total"] == 2

    def test_list_tasks_pagination(self, test_app, sample_task_data):
        """Test task list pagination."""
        # Create 3 tasks
        for i in range(3):
            test_app.post(
                "/api/v1/tasks", json={**sample_task_data, "title": f"Task {i}"}
            )

        # Get page 1 with page_size=2
        response = test_app.get("/api/v1/tasks?page=1&page_size=2")

        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert len(data["items"]) == 2
        assert data["total"] == 3
        assert data["has_more"] is True

    def test_list_tasks_filter_by_status(self, test_app, sample_task_data):
        """Test filtering tasks by status."""
        # Create tasks
        test_app.post("/api/v1/tasks", json=sample_task_data)

        response = test_app.get("/api/v1/tasks?status=pending")

        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert all(task["status"] == "pending" for task in data["items"])

    def test_list_tasks_filter_by_priority(self, test_app, sample_task_data):
        """Test filtering tasks by priority."""
        # Create tasks with different priorities
        test_app.post("/api/v1/tasks", json={**sample_task_data, "priority": "high"})
        test_app.post(
            "/api/v1/tasks",
            json={**sample_task_data, "title": "Low Task", "priority": "low"},
        )

        response = test_app.get("/api/v1/tasks?priority=high")

        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert len(data["items"]) == 1
        assert data["items"][0]["priority"] == "high"

    def test_list_tasks_filter_by_agent(
        self, test_app, sample_agent_data, sample_task_data
    ):
        """Test filtering tasks by agent ID."""
        # Create an agent
        agent_response = test_app.post("/api/v1/agents", json=sample_agent_data)
        agent_id = agent_response.json()["id"]

        # Create tasks
        test_app.post("/api/v1/tasks", json={**sample_task_data, "agent_id": agent_id})
        test_app.post(
            "/api/v1/tasks", json={**sample_task_data, "title": "Unassigned Task"}
        )

        response = test_app.get(f"/api/v1/tasks?agent_id={agent_id}")

        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert len(data["items"]) == 1
        assert data["items"][0]["agent_id"] == agent_id

    def test_get_task(self, test_app, sample_task_data):
        """Test getting a specific task."""
        # Create a task first
        create_response = test_app.post("/api/v1/tasks", json=sample_task_data)
        task_id = create_response.json()["id"]

        response = test_app.get(f"/api/v1/tasks/{task_id}")

        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert data["id"] == task_id
        assert data["title"] == sample_task_data["title"]

    def test_get_task_not_found(self, test_app):
        """Test getting non-existent task."""
        fake_id = "00000000-0000-0000-0000-000000000000"
        response = test_app.get(f"/api/v1/tasks/{fake_id}")

        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_update_task(self, test_app, sample_task_data):
        """Test updating a task."""
        # Create a task first
        create_response = test_app.post("/api/v1/tasks", json=sample_task_data)
        task_id = create_response.json()["id"]

        # Update the task
        update_data = {
            "title": "Updated Task",
            "status": "running",
        }

        response = test_app.put(f"/api/v1/tasks/{task_id}", json=update_data)

        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert data["title"] == "Updated Task"
        assert data["status"] == "running"

    def test_update_task_with_result(self, test_app, sample_task_data):
        """Test updating task with result."""
        # Create a task
        create_response = test_app.post("/api/v1/tasks", json=sample_task_data)
        task_id = create_response.json()["id"]

        # Update with result
        update_data = {
            "status": "completed",
            "result": {
                "output": "Task completed successfully",
                "metrics": {"duration": 123},
            },
        }

        response = test_app.put(f"/api/v1/tasks/{task_id}", json=update_data)

        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert data["status"] == "completed"
        assert data["result"]["output"] == "Task completed successfully"
        assert data["completed_at"] is not None

    def test_update_task_not_found(self, test_app):
        """Test updating non-existent task."""
        fake_id = "00000000-0000-0000-0000-000000000000"
        update_data = {"title": "Updated"}

        response = test_app.put(f"/api/v1/tasks/{fake_id}", json=update_data)

        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_execute_task(self, test_app, sample_task_data):
        """Test executing a task."""
        # Create a task first
        create_response = test_app.post("/api/v1/tasks", json=sample_task_data)
        task_id = create_response.json()["id"]

        # Execute the task (using /start endpoint)
        response = test_app.post(f"/api/v1/tasks/{task_id}/start")

        assert response.status_code == status.HTTP_202_ACCEPTED

        data = response.json()
        assert data["task_id"] == task_id
        assert data["status"] == "running"
        assert "started_at" in data
        assert data["message"] == "Task execution started"

        # Verify task status changed
        get_response = test_app.get(f"/api/v1/tasks/{task_id}")
        task_data = get_response.json()
        assert task_data["status"] == "running"
        assert task_data["started_at"] is not None

    def test_execute_task_not_found(self, test_app):
        """Test executing non-existent task."""
        fake_id = "00000000-0000-0000-0000-000000000000"
        response = test_app.post(f"/api/v1/tasks/{fake_id}/start")

        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_delete_task(self, test_app, sample_task_data):
        """Test deleting a task."""
        # Create a task first
        create_response = test_app.post("/api/v1/tasks", json=sample_task_data)
        task_id = create_response.json()["id"]

        # Delete the task
        response = test_app.delete(f"/api/v1/tasks/{task_id}")

        assert response.status_code == status.HTTP_204_NO_CONTENT

        # Verify task is deleted
        get_response = test_app.get(f"/api/v1/tasks/{task_id}")
        assert get_response.status_code == status.HTTP_404_NOT_FOUND

    def test_delete_task_not_found(self, test_app):
        """Test deleting non-existent task."""
        fake_id = "00000000-0000-0000-0000-000000000000"
        response = test_app.delete(f"/api/v1/tasks/{fake_id}")

        assert response.status_code == status.HTTP_404_NOT_FOUND
