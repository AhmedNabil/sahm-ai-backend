"""API v1 package."""

from fastapi import APIRouter

from .endpoints import agents, auth, health, session, tasks

api_router = APIRouter()

# Include endpoint routers
api_router.include_router(health.router, tags=["health"])
api_router.include_router(auth.router)  # /auth prefix included in router
api_router.include_router(session.router)  # /sessions prefix included in router
api_router.include_router(agents.router, prefix="/agents", tags=["agents"])
api_router.include_router(tasks.router, prefix="/tasks", tags=["tasks"])

__all__ = ["api_router"]
