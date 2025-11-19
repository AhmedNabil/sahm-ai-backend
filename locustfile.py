"""Load testing scenarios with Locust.

Run with:
    locust -f locustfile.py --host=http://localhost:8000

Or with web UI:
    locust -f locustfile.py --host=http://localhost:8000 --web-host=0.0.0.0 --web-port=8089
"""

import random
from locust import HttpUser, TaskSet, between, task


class AgentAPITasks(TaskSet):
    """Task set for Agent API operations."""

    def on_start(self):
        """Initialize test data when user starts."""
        self.agent_ids = []
        self.task_ids = []

        # Create some initial agents for testing
        for i in range(3):
            response = self.client.post(
                "/api/v1/agents",
                json={
                    "name": f"Load Test Agent {i}",
                    "description": "Agent for load testing",
                    "agent_type": "chat",
                    "config": {"model": "gpt-4", "temperature": 0.7},
                },
                catch_response=True,
            )
            if response.status_code == 201:
                agent_id = response.json().get("id")
                if agent_id:
                    self.agent_ids.append(agent_id)

    @task(5)  # Higher weight = more frequent
    def list_agents(self):
        """List agents with pagination."""
        page = random.randint(1, 3)
        self.client.get(
            f"/api/v1/agents?page={page}&page_size=20", name="/api/v1/agents [list]"
        )

    @task(3)
    def get_agent(self):
        """Get specific agent by ID."""
        if self.agent_ids:
            agent_id = random.choice(self.agent_ids)
            self.client.get(
                f"/api/v1/agents/{agent_id}", name="/api/v1/agents/{id} [get]"
            )

    @task(2)
    def create_agent(self):
        """Create new agent."""
        agent_type = random.choice(["chat", "task", "analysis"])
        response = self.client.post(
            "/api/v1/agents",
            json={
                "name": f"Test Agent {random.randint(1000, 9999)}",
                "description": "Load test agent",
                "agent_type": agent_type,
                "config": {"temperature": random.uniform(0.5, 1.0)},
            },
            name="/api/v1/agents [create]",
            catch_response=True,
        )

        if response.status_code == 201:
            agent_id = response.json().get("id")
            if agent_id:
                self.agent_ids.append(agent_id)
                response.success()
        else:
            response.failure(f"Failed to create agent: {response.status_code}")

    @task(1)
    def update_agent(self):
        """Update existing agent."""
        if self.agent_ids:
            agent_id = random.choice(self.agent_ids)
            self.client.put(
                f"/api/v1/agents/{agent_id}",
                json={
                    "name": f"Updated Agent {random.randint(1000, 9999)}",
                    "config": {"temperature": random.uniform(0.5, 1.0)},
                },
                name="/api/v1/agents/{id} [update]",
            )

    @task(4)
    def list_tasks(self):
        """List tasks."""
        self.client.get("/api/v1/tasks", name="/api/v1/tasks [list]")

    @task(2)
    def create_task(self):
        """Create new task."""
        priority = random.choice(["low", "normal", "high"])
        response = self.client.post(
            "/api/v1/tasks",
            json={
                "title": f"Load Test Task {random.randint(1000, 9999)}",
                "description": "Task for load testing",
                "priority": priority,
                "input_data": {"test": True, "value": random.randint(1, 100)},
            },
            name="/api/v1/tasks [create]",
            catch_response=True,
        )

        if response.status_code == 201:
            task_id = response.json().get("id")
            if task_id:
                self.task_ids.append(task_id)
                response.success()

    @task(1)
    def filter_agents_by_type(self):
        """Filter agents by type."""
        agent_type = random.choice(["chat", "task", "analysis"])
        self.client.get(
            f"/api/v1/agents?agent_type={agent_type}",
            name="/api/v1/agents [filter by type]",
        )

    @task(1)
    def filter_tasks_by_priority(self):
        """Filter tasks by priority."""
        priority = random.choice(["low", "normal", "high"])
        self.client.get(
            f"/api/v1/tasks?priority={priority}", name="/api/v1/tasks [filter]"
        )


class APIUser(HttpUser):
    """Simulated API user for load testing."""

    tasks = [AgentAPITasks]
    wait_time = between(1, 3)  # Wait 1-3 seconds between tasks

    def on_start(self):
        """Setup before user starts making requests."""
        # Check health endpoint first
        self.client.get("/api/v1/health")


class HealthCheckUser(HttpUser):
    """User that only checks health endpoint (simulating monitoring)."""

    wait_time = between(5, 10)

    @task
    def check_health(self):
        """Check health endpoint."""
        self.client.get("/api/v1/health")

    @task
    def check_readiness(self):
        """Check readiness endpoint."""
        self.client.get("/api/v1/health/ready")


class BurstTrafficUser(HttpUser):
    """User simulating burst traffic patterns."""

    tasks = [AgentAPITasks]
    wait_time = between(0.1, 0.5)  # Very short wait time for burst traffic


# Custom load shape for gradual ramp-up
from locust import LoadTestShape


class StepLoadShape(LoadTestShape):
    """
    A step load shape where user count increases in steps.

    Step 1: 10 users for 60 seconds
    Step 2: 25 users for 60 seconds
    Step 3: 50 users for 60 seconds
    Step 4: 100 users for 60 seconds
    Then stops
    """

    step_time = 60
    step_load = 10
    spawn_rate = 5
    time_limit = 240  # Total duration: 4 minutes

    def tick(self):
        """Define user count at each step."""
        run_time = self.get_run_time()

        if run_time > self.time_limit:
            return None

        current_step = run_time // self.step_time
        return int((current_step + 1) * self.step_load), self.spawn_rate
