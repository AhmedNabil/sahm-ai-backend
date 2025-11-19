"""Feature flag middleware and utilities."""


from fastapi import Depends, HTTPException, Request

from src.consts.http import STATUS_403_FORBIDDEN
from src.infrastructure.database import get_session
from src.infrastructure.repositories.feature_flag_repository import (
    FeatureFlagRepository,
)
from src.models.feature_flag import FeatureFlag, FeatureFlagService


async def get_feature_flags_cache(request: Request) -> dict[str, FeatureFlag]:
    """Get feature flags cache for the request.

    Caches flags in request state to avoid multiple DB queries.

    Args:
        request: FastAPI request

    Returns:
        Dictionary mapping flag names to FeatureFlag instances
    """
    # Check if already cached in request state
    if hasattr(request.state, "feature_flags_cache"):
        return request.state.feature_flags_cache

    # Load from database
    async for session in get_session():
        repository = FeatureFlagRepository(session)
        cache = await repository.get_flags_cache()
        request.state.feature_flags_cache = cache
        return cache


async def is_feature_enabled(
    feature_name: str,
    request: Request,
    flags_cache: dict[str, FeatureFlag] = Depends(get_feature_flags_cache),
    default: bool = False,
) -> bool:
    """Check if a feature flag is enabled for the current user.

    Args:
        feature_name: Name of the feature flag
        request: FastAPI request
        flags_cache: Feature flags cache (injected)
        default: Default value if flag not found

    Returns:
        True if feature is enabled

    Example:
        @app.get("/new-feature")
        async def new_feature(
            enabled: bool = Depends(
                lambda req, cache: is_feature_enabled("new_feature", req, cache)
            )
        ):
            if not enabled:
                raise HTTPException(status_code=403, detail="Feature not available")
            return {"feature": "enabled"}
    """
    # Get user ID from request state (set by auth middleware)
    user_id = getattr(request.state, "user_id", None)

    # Get user groups (if available)
    user_groups = getattr(request.state, "user_groups", None)

    return FeatureFlagService.is_enabled_by_name(
        flag_name=feature_name,
        flags_cache=flags_cache,
        user_id=user_id,
        user_groups=user_groups,
        default=default,
    )


def require_feature(feature_name: str):
    """Decorator to require a feature flag to be enabled.

    Args:
        feature_name: Name of the required feature flag

    Returns:
        Dependency function that raises 403 if feature is disabled

    Example:
        @app.get("/beta-feature")
        async def beta_feature(
            _: None = Depends(require_feature("beta_features"))
        ):
            return {"message": "Beta feature enabled!"}
    """

    async def check_feature(
        request: Request,
        flags_cache: dict[str, FeatureFlag] = Depends(get_feature_flags_cache),
    ):
        enabled = await is_feature_enabled(
            feature_name=feature_name,
            request=request,
            flags_cache=flags_cache,
            default=False,
        )

        if not enabled:
            raise HTTPException(
                status_code=STATUS_403_FORBIDDEN,
                detail=f"Feature '{feature_name}' is not available",
            )

        return None

    return check_feature


async def get_user_features(
    request: Request,
    flags_cache: dict[str, FeatureFlag] = Depends(get_feature_flags_cache),
) -> list[str]:
    """Get list of enabled features for the current user.

    Args:
        request: FastAPI request
        flags_cache: Feature flags cache (injected)

    Returns:
        List of enabled feature names

    Example:
        @app.get("/features")
        async def list_features(
            features: list[str] = Depends(get_user_features)
        ):
            return {"enabled_features": features}
    """
    user_id = getattr(request.state, "user_id", None)
    user_groups = getattr(request.state, "user_groups", None)

    flags = list(flags_cache.values())
    return FeatureFlagService.get_enabled_features(flags, user_id, user_groups)
