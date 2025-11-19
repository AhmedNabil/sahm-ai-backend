"""Unit tests for custom middleware.

Test file: tests/test_middleware.py
"""

from unittest.mock import patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.core.middleware import MetricsMiddleware


@pytest.fixture
def app_with_middleware():
    """Create a test FastAPI app with MetricsMiddleware."""
    from fastapi import Request
    from fastapi.responses import JSONResponse

    app = FastAPI()
    app.add_middleware(MetricsMiddleware)

    # Add exception handler to convert exceptions to 500 responses
    @app.exception_handler(Exception)
    async def generic_exception_handler(request: Request, exc: Exception):
        return JSONResponse(status_code=500, content={"detail": str(exc)})

    @app.get("/test")
    async def test_endpoint():
        return {"message": "test"}

    @app.get("/error")
    async def error_endpoint():
        raise ValueError("Test error")

    return app


@pytest.fixture
def client(app_with_middleware):
    """Create test client."""
    return TestClient(app_with_middleware, raise_server_exceptions=False)


def test_middleware_tracks_successful_request(client):
    """Test middleware tracks metrics for successful requests."""
    with (
        patch("src.core.middleware.http_requests_total") as mock_counter,
        patch("src.core.middleware.http_request_duration_seconds") as mock_histogram,
    ):
        # Act
        response = client.get("/test")

        # Assert
        assert response.status_code == 200

        # Check counter was incremented
        mock_counter.labels.assert_called_once()
        labels_call = mock_counter.labels.call_args
        assert labels_call.kwargs["method"] == "GET"
        assert labels_call.kwargs["endpoint"] == "/test"
        assert labels_call.kwargs["status"] == 200

        # Check histogram was observed
        mock_histogram.labels.assert_called_once()
        histogram_call = mock_histogram.labels.call_args
        assert histogram_call.kwargs["method"] == "GET"
        assert histogram_call.kwargs["endpoint"] == "/test"


def test_middleware_tracks_error_request(client):
    """Test middleware tracks metrics for error requests."""
    with (
        patch("src.core.middleware.http_requests_total") as mock_counter,
        patch("src.core.middleware.http_request_duration_seconds") as mock_histogram,
    ):
        # Act
        response = client.get("/error")

        # Assert
        assert response.status_code == 500

        # Check counter was incremented with error status
        mock_counter.labels.assert_called_once()
        labels_call = mock_counter.labels.call_args
        assert labels_call.kwargs["status"] == 500


def test_middleware_measures_request_duration(client):
    """Test middleware measures request duration."""
    with (
        patch("src.core.middleware.http_request_duration_seconds") as mock_histogram,
        patch("src.core.middleware.time.time") as mock_time,
    ):
        # Mock time to simulate 0.5 second request
        # Note: Only mock the time.time calls in our middleware, not all time.time calls
        call_count = {"count": 0}

        def time_side_effect():
            call_count["count"] += 1
            if call_count["count"] == 1:
                return 100.0
            return 100.5

        mock_time.side_effect = time_side_effect

        # Act
        client.get("/test")

        # Assert
        observe_mock = mock_histogram.labels.return_value.observe
        observe_mock.assert_called()
        # Get the duration that was observed (first call, first argument)
        duration = observe_mock.call_args[0][0]
        assert duration == pytest.approx(0.5, rel=0.01)


@pytest.mark.asyncio
async def test_middleware_handles_async_requests():
    """Test middleware works with async endpoints."""
    app = FastAPI()
    app.add_middleware(MetricsMiddleware)

    call_count = 0

    @app.get("/async-test")
    async def async_endpoint():
        nonlocal call_count
        call_count += 1
        return {"count": call_count}

    client = TestClient(app)

    with patch("src.core.middleware.http_requests_total"):
        response = client.get("/async-test")

        assert response.status_code == 200
        assert call_count == 1
