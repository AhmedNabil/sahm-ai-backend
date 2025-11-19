"""Redis cache service implementation."""

import json
from typing import Any

from redis.asyncio import Redis

from src.core.abstractions import CacheService
from src.core.logging import get_logger

logger = get_logger(__name__)


class RedisCacheService(CacheService):
    """Redis implementation of cache service."""

    def __init__(self, redis_url: str = "redis://localhost:6379/0"):
        """Initialize Redis cache service.

        Args:
            redis_url: Redis connection URL
        """
        self.redis_url = redis_url
        self._redis: Redis | None = None
        logger.info("redis_cache_service_initialized", redis_url=redis_url)

    async def _get_redis(self) -> Redis:
        """Get Redis connection (lazy initialization).

        Returns:
            Redis client instance
        """
        if self._redis is None:
            self._redis = Redis.from_url(
                self.redis_url,
                encoding="utf-8",
                decode_responses=True,
            )
            logger.info("redis_connection_established")
        return self._redis

    async def get(self, key: str) -> str | None:
        """Get value from cache.

        Args:
            key: Cache key

        Returns:
            Cached value or None if not found
        """
        try:
            redis = await self._get_redis()
            value = await redis.get(key)
            if value:
                logger.debug("cache_hit", key=key)
            else:
                logger.debug("cache_miss", key=key)
            return value
        except Exception as e:
            logger.error("cache_get_failed", key=key, error=str(e))
            return None

    async def set(self, key: str, value: str, ttl: int = 3600) -> bool:
        """Set value in cache.

        Args:
            key: Cache key
            value: Value to cache
            ttl: Time to live in seconds (default: 1 hour)

        Returns:
            True if successful, False otherwise
        """
        try:
            redis = await self._get_redis()
            await redis.setex(key, ttl, value)
            logger.debug("cache_set", key=key, ttl=ttl)
            return True
        except Exception as e:
            logger.error("cache_set_failed", key=key, error=str(e))
            return False

    async def delete(self, key: str) -> bool:
        """Delete value from cache.

        Args:
            key: Cache key

        Returns:
            True if deleted, False otherwise
        """
        try:
            redis = await self._get_redis()
            result = await redis.delete(key)
            logger.debug("cache_delete", key=key, deleted=bool(result))
            return bool(result)
        except Exception as e:
            logger.error("cache_delete_failed", key=key, error=str(e))
            return False

    async def exists(self, key: str) -> bool:
        """Check if key exists in cache.

        Args:
            key: Cache key

        Returns:
            True if exists, False otherwise
        """
        try:
            redis = await self._get_redis()
            result = await redis.exists(key)
            return bool(result)
        except Exception as e:
            logger.error("cache_exists_failed", key=key, error=str(e))
            return False

    async def increment(self, key: str, amount: int = 1) -> int:
        """Increment counter in cache.

        Args:
            key: Cache key
            amount: Amount to increment by

        Returns:
            New value after increment
        """
        try:
            redis = await self._get_redis()
            result = await redis.incrby(key, amount)
            logger.debug("cache_increment", key=key, amount=amount, new_value=result)
            return result
        except Exception as e:
            logger.error("cache_increment_failed", key=key, error=str(e))
            return 0

    async def set_json(self, key: str, value: Any, ttl: int = 3600) -> bool:
        """Set JSON-serializable value in cache.

        Args:
            key: Cache key
            value: Value to serialize and cache
            ttl: Time to live in seconds

        Returns:
            True if successful, False otherwise
        """
        try:
            json_str = json.dumps(value)
            return await self.set(key, json_str, ttl)
        except Exception as e:
            logger.error("cache_set_json_failed", key=key, error=str(e))
            return False

    async def get_json(self, key: str) -> Any | None:
        """Get and deserialize JSON value from cache.

        Args:
            key: Cache key

        Returns:
            Deserialized value or None
        """
        try:
            value = await self.get(key)
            if value:
                return json.loads(value)
            return None
        except Exception as e:
            logger.error("cache_get_json_failed", key=key, error=str(e))
            return None

    async def close(self):
        """Close Redis connection."""
        if self._redis:
            await self._redis.aclose()
            self._redis = None
            logger.info("redis_connection_closed")


# Singleton instance
_cache_service: RedisCacheService | None = None


def get_cache_service() -> RedisCacheService:
    """Get cache service singleton.

    Returns:
        Cache service instance
    """
    global _cache_service
    if _cache_service is None:
        from src.core.config import get_settings

        settings = get_settings()
        redis_url = getattr(settings, "redis_url", "redis://localhost:6379/0")
        _cache_service = RedisCacheService(redis_url)
    return _cache_service


# Convenience functions for common caching patterns


async def cache_agent(agent_id: str, agent_data: dict, ttl: int = 300) -> bool:
    """Cache agent configuration.

    Args:
        agent_id: Agent ID
        agent_data: Agent configuration data
        ttl: Time to live in seconds (default: 5 minutes)

    Returns:
        True if successful
    """
    cache = get_cache_service()
    key = f"agent:{agent_id}"
    return await cache.set_json(key, agent_data, ttl)


async def get_cached_agent(agent_id: str) -> dict | None:
    """Get cached agent configuration.

    Args:
        agent_id: Agent ID

    Returns:
        Agent data or None if not cached
    """
    cache = get_cache_service()
    key = f"agent:{agent_id}"
    return await cache.get_json(key)


async def invalidate_agent_cache(agent_id: str) -> bool:
    """Invalidate cached agent configuration.

    Args:
        agent_id: Agent ID

    Returns:
        True if cache was invalidated
    """
    cache = get_cache_service()
    key = f"agent:{agent_id}"
    return await cache.delete(key)


async def cache_query_result(query_hash: str, result: Any, ttl: int = 60) -> bool:
    """Cache database query result.

    Args:
        query_hash: Hash of query parameters
        result: Query result to cache
        ttl: Time to live in seconds (default: 1 minute)

    Returns:
        True if successful
    """
    cache = get_cache_service()
    key = f"query:{query_hash}"
    return await cache.set_json(key, result, ttl)


async def get_cached_query_result(query_hash: str) -> Any | None:
    """Get cached query result.

    Args:
        query_hash: Hash of query parameters

    Returns:
        Cached result or None if not found
    """
    cache = get_cache_service()
    key = f"query:{query_hash}"
    return await cache.get_json(key)
