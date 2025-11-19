"""API package for HTTP endpoints and request/response handling.

This package provides RESTful API endpoints following the new architecture
with proper separation of concerns and dependency injection.
"""

from .v1 import api_router

__all__ = ["api_router"]
