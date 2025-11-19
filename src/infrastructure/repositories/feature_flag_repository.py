"""Repository for feature flag operations."""

import json
from datetime import UTC, datetime

from sqlmodel import Session, select

from src.models.feature_flag import FeatureFlag, FeatureFlagStatus


class FeatureFlagRepository:
    """Repository for feature flag database operations."""

    def __init__(self, session: Session):
        """Initialize repository with database session.

        Args:
            session: SQLModel database session
        """
        self.session = session

    async def create_flag(
        self,
        name: str,
        description: str,
        status: FeatureFlagStatus = FeatureFlagStatus.DISABLED,
        percentage: int = 0,
        created_by: int | None = None,
        enabled_for_users: list[int] | None = None,
        enabled_for_groups: list[str] | None = None,
        metadata: dict | None = None,
    ) -> FeatureFlag:
        """Create a new feature flag.

        Args:
            name: Unique flag name
            description: Flag description
            status: Initial status
            percentage: Rollout percentage (0-100)
            created_by: User ID who created the flag
            enabled_for_users: List of user IDs with explicit access
            enabled_for_groups: List of groups with access
            metadata: Additional metadata

        Returns:
            Created FeatureFlag instance
        """
        flag = FeatureFlag(
            name=name,
            description=description,
            status=status,
            percentage=percentage,
            created_by=created_by,
            enabled_for_users=(
                json.dumps(enabled_for_users) if enabled_for_users else None
            ),
            enabled_for_groups=(
                json.dumps(enabled_for_groups) if enabled_for_groups else None
            ),
            metadata=json.dumps(metadata) if metadata else None,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        self.session.add(flag)
        self.session.commit()
        self.session.refresh(flag)
        return flag

    async def get_by_id(self, flag_id: int) -> FeatureFlag | None:
        """Get feature flag by ID.

        Args:
            flag_id: Flag ID

        Returns:
            FeatureFlag instance or None
        """
        return self.session.get(FeatureFlag, flag_id)

    async def get_by_name(self, name: str) -> FeatureFlag | None:
        """Get feature flag by name.

        Args:
            name: Flag name

        Returns:
            FeatureFlag instance or None
        """
        statement = select(FeatureFlag).where(FeatureFlag.name == name)
        return self.session.exec(statement).first()

    async def get_all(self) -> list[FeatureFlag]:
        """Get all feature flags.

        Returns:
            List of all FeatureFlag instances
        """
        statement = select(FeatureFlag).order_by(FeatureFlag.name)
        return list(self.session.exec(statement).all())

    async def get_enabled_flags(self) -> list[FeatureFlag]:
        """Get all enabled feature flags.

        Returns:
            List of enabled FeatureFlag instances
        """
        statement = select(FeatureFlag).where(
            FeatureFlag.status.in_(
                [
                    FeatureFlagStatus.ENABLED,
                    FeatureFlagStatus.PERCENTAGE,
                ]
            )
        )
        return list(self.session.exec(statement).all())

    async def update_flag(
        self,
        flag_id: int,
        status: FeatureFlagStatus | None = None,
        percentage: int | None = None,
        description: str | None = None,
        enabled_for_users: list[int] | None = None,
        enabled_for_groups: list[str] | None = None,
        metadata: dict | None = None,
    ) -> FeatureFlag | None:
        """Update a feature flag.

        Args:
            flag_id: Flag ID
            status: New status
            percentage: New percentage
            description: New description
            enabled_for_users: New list of enabled users
            enabled_for_groups: New list of enabled groups
            metadata: New metadata

        Returns:
            Updated FeatureFlag instance or None if not found
        """
        flag = await self.get_by_id(flag_id)
        if not flag:
            return None

        if status is not None:
            flag.status = status
        if percentage is not None:
            flag.percentage = max(0, min(100, percentage))  # Clamp 0-100
        if description is not None:
            flag.description = description
        if enabled_for_users is not None:
            flag.enabled_for_users = json.dumps(enabled_for_users)
        if enabled_for_groups is not None:
            flag.enabled_for_groups = json.dumps(enabled_for_groups)
        if metadata is not None:
            flag.metadata = json.dumps(metadata)

        flag.updated_at = datetime.now(UTC)

        self.session.add(flag)
        self.session.commit()
        self.session.refresh(flag)
        return flag

    async def enable_flag(self, flag_id: int) -> FeatureFlag | None:
        """Enable a feature flag globally.

        Args:
            flag_id: Flag ID

        Returns:
            Updated FeatureFlag instance or None
        """
        return await self.update_flag(flag_id, status=FeatureFlagStatus.ENABLED)

    async def disable_flag(self, flag_id: int) -> FeatureFlag | None:
        """Disable a feature flag.

        Args:
            flag_id: Flag ID

        Returns:
            Updated FeatureFlag instance or None
        """
        return await self.update_flag(flag_id, status=FeatureFlagStatus.DISABLED)

    async def set_percentage(
        self, flag_id: int, percentage: int
    ) -> FeatureFlag | None:
        """Set percentage rollout for a flag.

        Args:
            flag_id: Flag ID
            percentage: Rollout percentage (0-100)

        Returns:
            Updated FeatureFlag instance or None
        """
        return await self.update_flag(
            flag_id,
            status=FeatureFlagStatus.PERCENTAGE,
            percentage=percentage,
        )

    async def delete_flag(self, flag_id: int) -> bool:
        """Delete a feature flag.

        Args:
            flag_id: Flag ID

        Returns:
            True if deleted, False if not found
        """
        flag = await self.get_by_id(flag_id)
        if not flag:
            return False

        self.session.delete(flag)
        self.session.commit()
        return True

    async def get_flags_cache(self) -> dict[str, FeatureFlag]:
        """Get all flags as a name->flag dictionary for fast lookups.

        Returns:
            Dictionary mapping flag names to FeatureFlag instances
        """
        flags = await self.get_all()
        return {flag.name: flag for flag in flags}
