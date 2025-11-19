"""Unit tests for health check endpoints."""

from fastapi import status


class TestHealthEndpoints:
    """Tests for health check endpoints."""

    def test_health_check(self, test_app):
        """Test health check endpoint returns correct data."""
        response = test_app.get("/api/v1/health")

        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert data["status"] == "healthy"
        assert "service" in data
        assert "version" in data
        assert "timestamp" in data
        assert "environment" in data

    def test_health_check_structure(self, test_app):
        """Test health check response structure."""
        response = test_app.get("/api/v1/health")
        data = response.json()

        # Check all required fields are present
        required_fields = ["status", "service", "version", "timestamp", "environment"]
        for field in required_fields:
            assert field in data, f"Missing required field: {field}"

    def test_readiness_check(self, test_app):
        """Test readiness check endpoint."""
        response = test_app.get("/api/v1/readiness")

        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert "ready" in data
        assert "checks" in data
        assert "timestamp" in data
        assert isinstance(data["ready"], bool)
        assert isinstance(data["checks"], dict)

    def test_readiness_check_components(self, test_app):
        """Test readiness check includes component checks."""
        response = test_app.get("/api/v1/readiness")
        data = response.json()

        checks = data["checks"]
        assert "database" in checks
        assert "cache" in checks

    def test_liveness_check(self, test_app):
        """Test liveness check endpoint."""
        response = test_app.get("/api/v1/liveness")

        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert "alive" in data
        assert data["alive"] is True
        assert "timestamp" in data

    def test_liveness_simple_response(self, test_app):
        """Test liveness check returns minimal response."""
        response = test_app.get("/api/v1/liveness")
        data = response.json()

        # Liveness should be very simple
        assert len(data) == 2  # Only alive and timestamp
        assert data["alive"] is True
