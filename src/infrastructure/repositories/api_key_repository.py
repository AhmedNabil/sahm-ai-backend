"""Repository for API key operations."""

import hashlib
import secrets
from datetime import UTC, datetime

from sqlmodel import Session, select

from src.models.api_key import APIKey


class APIKeyRepository:
    """Repository for API key database operations."""

    def __init__(self, session: Session):
        """Initialize repository with database session.

        Args:
            session: SQLModel database session
        """
        self.session = session

    @staticmethod
    def generate_api_key(prefix: str = "sk_live") -> tuple[str, str, str]:
        """Generate a new API key with hash and prefix.

        Args:
            prefix: Prefix for the API key (e.g., "sk_live", "sk_test")

        Returns:
            Tuple of (full_key, key_hash, prefix_with_identifier)

        Example:
            >>> full_key, key_hash, prefix = generate_api_key("sk_live")
            >>> print(full_key)  # "sk_live_abc123xyz789..."
            >>> print(prefix)    # "sk_live_abc123"
        """
        # Generate random key (32 bytes = 64 hex characters)
        random_key = secrets.token_hex(32)
        full_key = f"{prefix}_{random_key}"

        # Create SHA-256 hash
        key_hash = hashlib.sha256(full_key.encode()).hexdigest()

        # Create prefix for display (first 8 chars after prefix)
        prefix_display = f"{prefix}_{random_key[:6]}"

        return full_key, key_hash, prefix_display

    @staticmethod
    def hash_api_key(api_key: str) -> str:
        """Hash an API key using SHA-256.

        Args:
            api_key: The full API key to hash

        Returns:
            SHA-256 hash of the key
        """
        return hashlib.sha256(api_key.encode()).hexdigest()

    async def create_key(
        self,
        user_id: int,
        name: str,
        prefix: str = "sk_live",
        expires_at: datetime | None = None,
        permissions: str | None = None,
    ) -> tuple[APIKey, str]:
        """Create a new API key for a user.

        Args:
            user_id: ID of the user
            name: Descriptive name for the key
            prefix: Prefix for the API key
            expires_at: Optional expiration date
            permissions: Optional JSON string of permissions

        Returns:
            Tuple of (APIKey instance, full_api_key)
            Note: The full API key is only returned once at creation
        """
        # Generate key
        full_key, key_hash, prefix_display = self.generate_api_key(prefix)

        # Create API key record
        now = datetime.now()  # No timezone
        api_key = APIKey(
            user_id=user_id,
            name=name,
            key_hash=key_hash,
            prefix=prefix_display,
            created_at=now,
            expires_at=(
                expires_at.replace(tzinfo=None) if expires_at else None
            ),  # Remove timezone
            is_active=True,
            permissions=permissions,
        )

        self.session.add(api_key)
        await self.session.commit()
        await self.session.refresh(api_key)

        return api_key, full_key

    async def get_by_id(self, key_id: int) -> APIKey | None:
        """Get API key by ID.

        Args:
            key_id: API key ID

        Returns:
            APIKey instance or None if not found
        """
        return self.session.get(APIKey, key_id)

    async def get_by_hash(self, key_hash: str) -> APIKey | None:
        """Get API key by its hash.

        Args:
            key_hash: SHA-256 hash of the API key

        Returns:
            APIKey instance or None if not found
        """
        statement = select(APIKey).where(APIKey.key_hash == key_hash)
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def verify_key(self, full_key: str) -> APIKey | None:
        """Verify an API key and return the associated record.

        Args:
            full_key: The full API key to verify

        Returns:
            APIKey instance if valid and active, None otherwise
        """
        key_hash = self.hash_api_key(full_key)
        api_key = await self.get_by_hash(key_hash)

        if not api_key:
            return None

        # Check if key is active
        if not api_key.is_active:
            return None

        # Check if key is expired
        if api_key.expires_at:
            # Handle both timezone-aware and naive datetimes
            now = datetime.now(UTC)
            expires = api_key.expires_at
            # Convert to naive if needed for comparison
            if expires.tzinfo is not None:
                expires = expires.replace(tzinfo=None)
            now_naive = now.replace(tzinfo=None)
            if expires < now_naive:
                return None

        # Update last used timestamp
        api_key.last_used_at = datetime.now()
        self.session.add(api_key)
        await self.session.flush()  # Flush instead of commit

        return api_key

    async def get_by_user(self, user_id: int) -> list[APIKey]:
        """Get all API keys for a user.

        Args:
            user_id: User ID

        Returns:
            List of APIKey instances
        """
        statement = (
            select(APIKey)
            .where(APIKey.user_id == user_id)
            .order_by(APIKey.created_at.desc())
        )
        return list(self.session.exec(statement).all())

    async def deactivate_key(self, key_id: int) -> bool:
        """Deactivate an API key.

        Args:
            key_id: API key ID

        Returns:
            True if successful, False if key not found
        """
        api_key = await self.get_by_id(key_id)
        if not api_key:
            return False

        api_key.is_active = False
        self.session.add(api_key)
        self.session.commit()
        return True

    async def delete_key(self, key_id: int) -> bool:
        """Delete an API key.

        Args:
            key_id: API key ID

        Returns:
            True if successful, False if key not found
        """
        api_key = await self.get_by_id(key_id)
        if not api_key:
            return False

        self.session.delete(api_key)
        self.session.commit()
        return True

    async def cleanup_expired_keys(self) -> int:
        """Delete or deactivate expired API keys.

        Returns:
            Number of keys cleaned up
        """
        now = datetime.now(UTC)
        statement = (
            select(APIKey)
            .where(APIKey.expires_at.isnot(None))
            .where(APIKey.expires_at < now)
            .where(APIKey.is_active)
        )
        keys = list(self.session.exec(statement).all())

        for key in keys:
            key.is_active = False
            self.session.add(key)

        self.session.commit()
        return len(keys)
