"""Feature flags system for gradual feature rollout and A/B testing."""

import hashlib
import json
from datetime import UTC, datetime
from enum import Enum

from sqlmodel import Field, SQLModel


class FeatureFlagStatus(str, Enum):
    """Feature flag status."""

    ENABLED = "enabled"
    DISABLED = "disabled"
    PERCENTAGE = "percentage"  # Gradual rollout


class FeatureFlag(SQLModel, table=True):
    """Feature flag for controlling feature availability.

    Attributes:
        id: Primary key
        name: Unique feature flag name (e.g., "new_agent_ui", "advanced_search")
        description: Human-readable description of the feature
        status: Flag status (enabled, disabled, percentage)
        percentage: Rollout percentage (0-100) for gradual rollout
        enabled_for_users: JSON list of user IDs with explicit access
        enabled_for_groups: JSON list of user groups with access
        metadata: Additional metadata as JSON
        created_at: When the flag was created
        updated_at: Last update timestamp
        created_by: User ID who created the flag
    """

    __tablename__ = "feature_flags"
    __table_args__ = {"extend_existing": True}

    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(max_length=100, nullable=False, unique=True, index=True)
    description: str = Field(max_length=500, nullable=False)
    status: FeatureFlagStatus = Field(
        default=FeatureFlagStatus.DISABLED,
        nullable=False,
        index=True,
    )
    percentage: int = Field(default=0, nullable=False)  # 0-100
    enabled_for_users: str | None = Field(default=None)  # JSON array
    enabled_for_groups: str | None = Field(default=None)  # JSON array
    flag_metadata: str | None = Field(
        default=None, sa_column_kwargs={"name": "metadata"}
    )  # JSON object
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        nullable=False,
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        nullable=False,
    )
    created_by: int | None = Field(default=None, foreign_key="users.id")

    class Config:
        """Model configuration."""

        json_schema_extra = {
            "example": {
                "id": 1,
                "name": "new_chat_interface",
                "description": "New chat interface with streaming support",
                "status": "percentage",
                "percentage": 25,
                "enabled_for_users": "[1, 2, 3]",
                "enabled_for_groups": '["beta_testers", "admins"]',
                "metadata": '{"jira_ticket": "FEAT-123"}',
                "created_at": "2024-01-15T10:30:00Z",
                "updated_at": "2024-01-20T14:22:00Z",
                "created_by": 1,
            }
        }


class FeatureFlagService:
    """Service for checking feature flag status."""

    @staticmethod
    def _hash_user_id(flag_name: str, user_id: int) -> int:
        """Generate consistent hash for user+flag combination.

        Args:
            flag_name: Name of the feature flag
            user_id: User ID

        Returns:
            Hash value between 0-99
        """
        hash_input = f"{flag_name}:{user_id}"
        hash_hex = hashlib.sha256(hash_input.encode()).hexdigest()
        # Take first 8 hex chars and mod 100 for percentage
        return int(hash_hex[:8], 16) % 100

    @staticmethod
    def is_enabled(
        flag: FeatureFlag,
        user_id: int | None = None,
        user_groups: list[str] | None = None,
    ) -> bool:
        """Check if a feature flag is enabled for a user.

        Args:
            flag: FeatureFlag instance
            user_id: Optional user ID
            user_groups: Optional list of user groups

        Returns:
            True if feature is enabled for this user

        Example:
            flag = get_feature_flag("new_chat_interface")
            if FeatureFlagService.is_enabled(flag, user_id=123):
                # Show new chat interface
                return render_new_chat()
            else:
                # Show old chat interface
                return render_old_chat()
        """
        # If flag is globally enabled, return True
        if flag.status == FeatureFlagStatus.ENABLED:
            return True

        # If flag is disabled, return False
        if flag.status == FeatureFlagStatus.DISABLED:
            return False

        # For percentage rollout, need user_id
        if flag.status == FeatureFlagStatus.PERCENTAGE:
            # Check if user is explicitly enabled
            if user_id and flag.enabled_for_users:
                try:
                    enabled_users = json.loads(flag.enabled_for_users)
                    if user_id in enabled_users:
                        return True
                except Exception:
                    pass

            # Check if user's group is enabled
            if user_groups and flag.enabled_for_groups:
                try:
                    enabled_groups = json.loads(flag.enabled_for_groups)
                    if any(group in enabled_groups for group in user_groups):
                        return True
                except Exception:
                    pass

            # Percentage-based rollout
            if user_id:
                user_hash = FeatureFlagService._hash_user_id(flag.name, user_id)
                return user_hash < flag.percentage

            # No user_id provided for percentage rollout
            return False

        return False

    @staticmethod
    def is_enabled_by_name(
        flag_name: str,
        flags_cache: dict[str, FeatureFlag],
        user_id: int | None = None,
        user_groups: list[str] | None = None,
        default: bool = False,
    ) -> bool:
        """Check if a feature flag is enabled by name.

        Args:
            flag_name: Name of the feature flag
            flags_cache: Dictionary of flag_name -> FeatureFlag
            user_id: Optional user ID
            user_groups: Optional list of user groups
            default: Default value if flag not found

        Returns:
            True if feature is enabled, default if flag not found
        """
        flag = flags_cache.get(flag_name)
        if not flag:
            return default

        return FeatureFlagService.is_enabled(flag, user_id, user_groups)

    @staticmethod
    def get_enabled_features(
        flags: list[FeatureFlag],
        user_id: int | None = None,
        user_groups: list[str] | None = None,
    ) -> list[str]:
        """Get list of enabled feature names for a user.

        Args:
            flags: List of all FeatureFlag instances
            user_id: Optional user ID
            user_groups: Optional list of user groups

        Returns:
            List of enabled feature flag names
        """
        enabled = []
        for flag in flags:
            if FeatureFlagService.is_enabled(flag, user_id, user_groups):
                enabled.append(flag.name)
        return enabled
