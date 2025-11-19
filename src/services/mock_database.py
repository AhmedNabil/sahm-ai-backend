"""Mock database service for testing parallel execution.

Simulates realistic database latencies for customer, order, and product queries.
Used to demonstrate 2-3x speedup with parallel execution patterns.
"""

import asyncio
import random
from datetime import datetime, timedelta
from typing import Any

from ..core.logging import get_logger

logger = get_logger(__name__)


# ============================================
# MOCK CUSTOMER DATA
# ============================================

MOCK_CUSTOMERS = {
    "01012345678": {
        "customer_id": "CUST001",
        "name": "أحمد محمد",
        "phone": "01012345678",
        "customer_type": "متجر",  # Store
        "business_name": "سوبر ماركت النصر",
        "address": "شارع الجمهورية، المنصورة",
        "credit_limit": 50000,
        "current_balance": 12500,
        "created_at": "2023-01-15",
    },
    "01098765432": {
        "customer_id": "CUST002",
        "name": "فاطمة حسن",
        "phone": "01098765432",
        "customer_type": "كافيه",  # Cafe
        "business_name": "كافيه الأصدقاء",
        "address": "كورنيش النيل، القاهرة",
        "credit_limit": 30000,
        "current_balance": 5000,
        "created_at": "2023-03-20",
    },
    "01123456789": {
        "customer_id": "CUST003",
        "name": "محمود السيد",
        "phone": "01123456789",
        "customer_type": "مطعم",  # Restaurant
        "business_name": "مطعم الفلاح",
        "address": "ميدان الساعة، الإسكندرية",
        "credit_limit": 80000,
        "current_balance": 25000,
        "created_at": "2022-11-10",
    },
}

MOCK_SEGMENTS = {
    "CUST001": {
        "segment": "VIP",
        "total_lifetime_value": 250000,
        "avg_order_value": 3500,
        "order_frequency": "weekly",
        "preferred_products": ["لبن جهينة", "عصير بيتي", "زبادي دانون"],
        "default_discount": 0.12,
    },
    "CUST002": {
        "segment": "Regular",
        "total_lifetime_value": 85000,
        "avg_order_value": 1200,
        "order_frequency": "bi-weekly",
        "preferred_products": ["عصير بيتي", "قشطة"],
        "default_discount": 0.08,
    },
    "CUST003": {
        "segment": "Premium",
        "total_lifetime_value": 180000,
        "avg_order_value": 4200,
        "order_frequency": "weekly",
        "preferred_products": ["لبن المراعي", "جبنة كيري", "زبادي دانون"],
        "default_discount": 0.10,
    },
}

MOCK_ORDER_HISTORY = {
    "CUST001": [
        {
            "order_id": "ORD20241105001",
            "date": "2024-11-05",
            "total": 3200,
            "items": [
                {"product": "لبن جهينة 1 لتر", "quantity": 50, "price": 25},
                {"product": "عصير بيتي برتقال", "quantity": 30, "price": 35},
            ],
            "status": "delivered",
        },
        {
            "order_id": "ORD20241028001",
            "date": "2024-10-28",
            "total": 4100,
            "items": [
                {"product": "لبن جهينة 1 لتر", "quantity": 60, "price": 25},
                {"product": "زبادي دانون", "quantity": 40, "price": 15},
            ],
            "status": "delivered",
        },
    ],
    "CUST002": [
        {
            "order_id": "ORD20241101002",
            "date": "2024-11-01",
            "total": 1400,
            "items": [
                {"product": "عصير بيتي مانجو", "quantity": 20, "price": 35},
                {"product": "قشطة لباني", "quantity": 15, "price": 30},
            ],
            "status": "delivered",
        },
    ],
    "CUST003": [
        {
            "order_id": "ORD20241107003",
            "date": "2024-11-07",
            "total": 5200,
            "items": [
                {"product": "لبن المراعي 1 لتر", "quantity": 80, "price": 28},
                {"product": "جبنة كيري مثلثات", "quantity": 30, "price": 45},
            ],
            "status": "delivered",
        },
    ],
}


# ============================================
# DATABASE SIMULATION FUNCTIONS
# ============================================


async def get_customer(phone_number: str) -> dict[str, Any] | None:
    """Simulate customer lookup with realistic DB latency.

    Args:
        phone_number: Customer phone number

    Returns:
        Customer data or None if not found

    Note:
        Simulates 80-120ms database query latency
    """
    latency = random.uniform(0.08, 0.12)
    await asyncio.sleep(latency)

    customer = MOCK_CUSTOMERS.get(phone_number)
    if customer:
        logger.info(
            "customer_lookup_success",
            phone=phone_number,
            customer_id=customer["customer_id"],
            latency_ms=int(latency * 1000),
        )
    else:
        logger.warning("customer_not_found", phone=phone_number)

    return customer


async def get_order_history(phone_number: str, limit: int = 5) -> list[dict[str, Any]]:
    """Simulate order history lookup with realistic DB latency.

    Args:
        phone_number: Customer phone number
        limit: Maximum number of orders to return

    Returns:
        List of recent orders

    Note:
        Simulates 90-150ms database query latency (more complex query)
    """
    latency = random.uniform(0.09, 0.15)
    await asyncio.sleep(latency)

    customer = MOCK_CUSTOMERS.get(phone_number)
    if not customer:
        logger.warning("order_history_customer_not_found", phone=phone_number)
        return []

    customer_id = customer["customer_id"]
    orders = MOCK_ORDER_HISTORY.get(customer_id, [])[:limit]

    logger.info(
        "order_history_lookup_success",
        customer_id=customer_id,
        order_count=len(orders),
        latency_ms=int(latency * 1000),
    )

    return orders


async def get_segment(phone_number: str) -> dict[str, Any] | None:
    """Simulate customer segment lookup with realistic DB latency.

    Args:
        phone_number: Customer phone number

    Returns:
        Customer segment data or None if not found

    Note:
        Simulates 70-110ms database query latency
    """
    latency = random.uniform(0.07, 0.11)
    await asyncio.sleep(latency)

    customer = MOCK_CUSTOMERS.get(phone_number)
    if not customer:
        logger.warning("segment_lookup_customer_not_found", phone=phone_number)
        return None

    customer_id = customer["customer_id"]
    segment = MOCK_SEGMENTS.get(customer_id)

    if segment:
        logger.info(
            "segment_lookup_success",
            customer_id=customer_id,
            segment=segment["segment"],
            latency_ms=int(latency * 1000),
        )

    return segment


async def get_product_catalog(category: str | None = None) -> list[dict[str, Any]]:
    """Simulate product catalog query with realistic DB latency.

    Args:
        category: Product category filter (ألبان، عصائر، جبنة، زبادي)

    Returns:
        List of products

    Note:
        Simulates 100-140ms database query latency
    """
    latency = random.uniform(0.10, 0.14)
    await asyncio.sleep(latency)

    products = [
        {
            "product_id": "PROD001",
            "name": "لبن جهينة 1 لتر",
            "category": "ألبان",
            "price": 25,
            "unit": "كرتونة (12 قطعة)",
        },
        {
            "product_id": "PROD002",
            "name": "عصير بيتي برتقال",
            "category": "عصائر",
            "price": 35,
            "unit": "كرتونة (24 قطعة)",
        },
        {
            "product_id": "PROD003",
            "name": "زبادي دانون",
            "category": "زبادي",
            "price": 15,
            "unit": "كرتونة (20 قطعة)",
        },
        {
            "product_id": "PROD004",
            "name": "جبنة كيري مثلثات",
            "category": "جبنة",
            "price": 45,
            "unit": "كرتونة (12 علبة)",
        },
        {
            "product_id": "PROD005",
            "name": "لبن المراعي 1 لتر",
            "category": "ألبان",
            "price": 28,
            "unit": "كرتونة (12 قطعة)",
        },
    ]

    if category:
        products = [p for p in products if p["category"] == category]

    logger.info(
        "product_catalog_query",
        category=category,
        product_count=len(products),
        latency_ms=int(latency * 1000),
    )

    return products


async def check_inventory(product_id: str) -> dict[str, Any]:
    """Simulate inventory check with realistic DB latency.

    Args:
        product_id: Product ID

    Returns:
        Inventory status

    Note:
        Simulates 60-100ms database query latency
    """
    latency = random.uniform(0.06, 0.10)
    await asyncio.sleep(latency)

    # Mock inventory data
    inventory = {
        "product_id": product_id,
        "available": random.choice([True, True, True, False]),  # 75% in stock
        "quantity": random.randint(50, 500),
        "warehouse": "مستودع القاهرة الرئيسي",
        "next_restock": (
            datetime.now() + timedelta(days=random.randint(1, 7))
        ).strftime("%Y-%m-%d"),
    }

    logger.info(
        "inventory_check",
        product_id=product_id,
        available=inventory["available"],
        latency_ms=int(latency * 1000),
    )

    return inventory


async def get_pricing(customer_id: str, product_ids: list[str]) -> dict[str, float]:
    """Simulate pricing calculation with realistic DB latency.

    Args:
        customer_id: Customer ID
        product_ids: List of product IDs

    Returns:
        Dict mapping product_id to price

    Note:
        Simulates 80-120ms database query latency
    """
    latency = random.uniform(0.08, 0.12)
    await asyncio.sleep(latency)

    # Mock pricing based on customer segment
    segment = MOCK_SEGMENTS.get(customer_id)
    discount = segment["default_discount"] if segment else 0.0

    base_prices = {
        "PROD001": 25,
        "PROD002": 35,
        "PROD003": 15,
        "PROD004": 45,
        "PROD005": 28,
    }

    pricing = {pid: base_prices.get(pid, 0) * (1 - discount) for pid in product_ids}

    logger.info(
        "pricing_calculation",
        customer_id=customer_id,
        product_count=len(product_ids),
        discount=discount,
        latency_ms=int(latency * 1000),
    )

    return pricing


async def create_order(customer_id: str, items: list[dict]) -> dict[str, Any]:
    """Simulate order creation with realistic DB latency.

    Args:
        customer_id: Customer ID
        items: List of order items

    Returns:
        Created order data

    Note:
        Simulates 120-180ms database write latency
    """
    latency = random.uniform(0.12, 0.18)
    await asyncio.sleep(latency)

    order_id = f"ORD{datetime.now().strftime('%Y%m%d')}{random.randint(100, 999)}"
    total = sum(item["quantity"] * item["price"] for item in items)

    order = {
        "order_id": order_id,
        "customer_id": customer_id,
        "items": items,
        "total": total,
        "status": "pending",
        "created_at": datetime.now().isoformat(),
    }

    logger.info(
        "order_created",
        order_id=order_id,
        customer_id=customer_id,
        total=total,
        latency_ms=int(latency * 1000),
    )

    return order
