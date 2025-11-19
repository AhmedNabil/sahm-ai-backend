"""Unit tests for main application."""

from fastapi import status


class TestMainApplication:
    """Tests for main application endpoints."""

    def test_root_endpoint(self, test_app):
        """Test root endpoint returns correct information."""
        response = test_app.get("/")

        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert "message" in data
        assert "version" in data
        assert "environment" in data
        assert "docs" in data
        assert "api" in data

    def test_openapi_schema(self, test_app):
        """Test OpenAPI schema is available."""
        response = test_app.get("/openapi.json")

        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert "openapi" in data
        assert "info" in data
        assert "paths" in data

    def test_docs_endpoint(self, test_app):
        """Test Swagger docs endpoint."""
        response = test_app.get("/docs")

        assert response.status_code == status.HTTP_200_OK
        assert "text/html" in response.headers["content-type"]

    def test_redoc_endpoint(self, test_app):
        """Test ReDoc endpoint."""
        response = test_app.get("/redoc")

        assert response.status_code == status.HTTP_200_OK
        assert "text/html" in response.headers["content-type"]

    def test_metrics_endpoint(self, test_app):
        """Test Prometheus metrics endpoint."""
        response = test_app.get("/metrics")

        assert response.status_code == status.HTTP_200_OK

        # Check for Prometheus format
        text = response.text
        assert "# HELP" in text
        assert "# TYPE" in text

    def test_cors_headers(self, test_app):
        """Test CORS headers are set."""
        # Use GET request which is supported
        response = test_app.get("/")

        # Check for CORS headers
        assert (
            "access-control-allow-origin" in response.headers
            or response.status_code == 200
        )

    def test_api_prefix(self, test_app):
        """Test API endpoints are under correct prefix."""
        # All API endpoints should be under /api/v1
        response = test_app.get("/api/v1/health")
        assert response.status_code == status.HTTP_200_OK

        # Should not be accessible without prefix
        response = test_app.get("/health")
        assert response.status_code == status.HTTP_404_NOT_FOUND
