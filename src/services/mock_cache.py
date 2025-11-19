"""Mock cache service for testing parallel execution.

Simulates Redis cache with realistic latencies for frequently accessed data.
Used to demonstrate cache-first patterns and performance optimization.
"""

import asyncio
import random
from typing import Any

from ..core.logging import get_logger

logger = get_logger(__name__)


# ============================================
# IN-MEMORY CACHE STORE
# ============================================

_cache_store: dict[str, Any] = {}


# ============================================
# CACHE SIMULATION FUNCTIONS
# ============================================


async def get_customer(phone_number: str) -> dict[str, Any] | None:
    """Simulate cache lookup for customer data.

    Args:
        phone_number: Customer phone number

    Returns:
        Cached customer data or None if not in cache

    Note:
        Simulates 5-15ms Redis latency (much faster than DB)
    """
    latency = random.uniform(0.005, 0.015)
    await asyncio.sleep(latency)

    key = f"customer:{phone_number}"
    customer = _cache_store.get(key)

    if customer:
        logger.info(
            "cache_hit",
            key=key,
            latency_ms=int(latency * 1000),
        )
    else:
        logger.info("cache_miss", key=key)

    return customer


async def set_customer(phone_number: str, data: dict[str, Any], ttl: int = 3600):
    """Simulate cache write for customer data.

    Args:
        phone_number: Customer phone number
        data: Customer data to cache
        ttl: Time to live in seconds (default 1 hour)

    Note:
        Simulates 3-8ms Redis write latency
    """
    latency = random.uniform(0.003, 0.008)
    await asyncio.sleep(latency)

    key = f"customer:{phone_number}"
    _cache_store[key] = data

    logger.info(
        "cache_set",
        key=key,
        ttl=ttl,
        latency_ms=int(latency * 1000),
    )


async def get_product_prices(customer_id: str) -> dict[str, float] | None:
    """Simulate cache lookup for customer-specific pricing.

    Args:
        customer_id: Customer ID

    Returns:
        Cached pricing data or None if not in cache

    Note:
        Simulates 5-15ms Redis latency
    """
    latency = random.uniform(0.005, 0.015)
    await asyncio.sleep(latency)

    key = f"pricing:{customer_id}"
    prices = _cache_store.get(key)

    if prices:
        logger.info("cache_hit", key=key, latency_ms=int(latency * 1000))
    else:
        logger.info("cache_miss", key=key)

    return prices


async def set_product_prices(
    customer_id: str, prices: dict[str, float], ttl: int = 1800
):
    """Simulate cache write for customer-specific pricing.

    Args:
        customer_id: Customer ID
        prices: Pricing data to cache
        ttl: Time to live in seconds (default 30 minutes)

    Note:
        Simulates 3-8ms Redis write latency
    """
    latency = random.uniform(0.003, 0.008)
    await asyncio.sleep(latency)

    key = f"pricing:{customer_id}"
    _cache_store[key] = prices

    logger.info("cache_set", key=key, ttl=ttl, latency_ms=int(latency * 1000))


async def get_inventory(product_id: str) -> dict[str, Any] | None:
    """Simulate cache lookup for inventory data.

    Args:
        product_id: Product ID

    Returns:
        Cached inventory data or None if not in cache

    Note:
        Simulates 5-15ms Redis latency
    """
    latency = random.uniform(0.005, 0.015)
    await asyncio.sleep(latency)

    key = f"inventory:{product_id}"
    inventory = _cache_store.get(key)

    if inventory:
        logger.info("cache_hit", key=key, latency_ms=int(latency * 1000))
    else:
        logger.info("cache_miss", key=key)

    return inventory


async def set_inventory(product_id: str, data: dict[str, Any], ttl: int = 300):
    """Simulate cache write for inventory data.

    Args:
        product_id: Product ID
        data: Inventory data to cache
        ttl: Time to live in seconds (default 5 minutes)

    Note:
        Simulates 3-8ms Redis write latency
    """
    latency = random.uniform(0.003, 0.008)
    await asyncio.sleep(latency)

    key = f"inventory:{product_id}"
    _cache_store[key] = data

    logger.info("cache_set", key=key, ttl=ttl, latency_ms=int(latency * 1000))


async def invalidate(pattern: str):
    """Simulate cache invalidation for keys matching pattern.

    Args:
        pattern: Key pattern to invalidate (e.g., "customer:*")

    Note:
        Simulates 10-20ms Redis scan + delete latency
    """
    latency = random.uniform(0.010, 0.020)
    await asyncio.sleep(latency)

    keys_to_delete = [k for k in _cache_store.keys() if pattern.replace("*", "") in k]

    for key in keys_to_delete:
        del _cache_store[key]

    logger.info(
        "cache_invalidate",
        pattern=pattern,
        deleted_count=len(keys_to_delete),
        latency_ms=int(latency * 1000),
    )


async def clear_all():
    """Clear all cached data (for testing only)."""
    _cache_store.clear()
    logger.info("cache_cleared")
