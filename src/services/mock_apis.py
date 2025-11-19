"""Mock external API service for testing parallel execution.

Simulates external API calls (promotions engine, payment gateway, delivery tracking)
with realistic latencies. Used to demonstrate parallel API call patterns.
"""

import asyncio
import random
from datetime import datetime, timedelta
from typing import Any

from ..core.logging import get_logger

logger = get_logger(__name__)


# ============================================
# MOCK PROMOTIONS ENGINE
# ============================================


async def get_active_promotions(customer_id: str) -> list[dict[str, Any]]:
    """Simulate promotions engine API call.

    Args:
        customer_id: Customer ID

    Returns:
        List of active promotions for customer

    Note:
        Simulates 100-200ms external API latency
    """
    latency = random.uniform(0.10, 0.20)
    await asyncio.sleep(latency)

    promotions = [
        {
            "promo_id": "PROMO001",
            "name": "خصم 15% على الألبان",
            "discount_type": "percentage",
            "discount_value": 0.15,
            "category": "ألبان",
            "min_quantity": 50,
            "valid_until": (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d"),
        },
        {
            "promo_id": "PROMO002",
            "name": "اشتري 3 كراتين عصير واحصل على 1 مجانا",
            "discount_type": "buy_x_get_y",
            "buy_quantity": 3,
            "free_quantity": 1,
            "category": "عصائر",
            "valid_until": (datetime.now() + timedelta(days=5)).strftime("%Y-%m-%d"),
        },
    ]

    # Random chance of no promotions
    if random.random() < 0.2:
        promotions = []

    logger.info(
        "promotions_api_call",
        customer_id=customer_id,
        promo_count=len(promotions),
        latency_ms=int(latency * 1000),
    )

    return promotions


async def calculate_discount(
    cart_items: list[dict], promotions: list[dict]
) -> dict[str, Any]:
    """Simulate discount calculation API call.

    Args:
        cart_items: List of items in cart
        promotions: List of applicable promotions

    Returns:
        Discount calculation result

    Note:
        Simulates 80-150ms external API latency
    """
    latency = random.uniform(0.08, 0.15)
    await asyncio.sleep(latency)

    subtotal = sum(item["quantity"] * item["price"] for item in cart_items)
    discount_amount = 0
    applied_promotions = []

    for promo in promotions:
        if promo["discount_type"] == "percentage":
            # Check if items meet minimum quantity
            category_items = [
                item
                for item in cart_items
                if item.get("category") == promo.get("category")
            ]
            category_total = sum(
                item["quantity"] * item["price"] for item in category_items
            )

            if sum(item["quantity"] for item in category_items) >= promo.get(
                "min_quantity", 0
            ):
                promo_discount = category_total * promo["discount_value"]
                discount_amount += promo_discount
                applied_promotions.append(
                    {
                        "promo_id": promo["promo_id"],
                        "name": promo["name"],
                        "discount_amount": promo_discount,
                    }
                )

    result = {
        "subtotal": subtotal,
        "discount_amount": round(discount_amount, 2),
        "total": round(subtotal - discount_amount, 2),
        "applied_promotions": applied_promotions,
    }

    logger.info(
        "discount_calculation",
        subtotal=subtotal,
        discount=discount_amount,
        latency_ms=int(latency * 1000),
    )

    return result


# ============================================
# MOCK PAYMENT GATEWAY
# ============================================


async def verify_credit_limit(customer_id: str, order_total: float) -> dict[str, Any]:
    """Simulate credit limit verification API call.

    Args:
        customer_id: Customer ID
        order_total: Total order amount

    Returns:
        Credit verification result

    Note:
        Simulates 120-180ms payment gateway latency
    """
    latency = random.uniform(0.12, 0.18)
    await asyncio.sleep(latency)

    # Mock credit limits
    credit_limits = {
        "CUST001": 50000,
        "CUST002": 30000,
        "CUST003": 80000,
    }

    current_balances = {
        "CUST001": 12500,
        "CUST002": 5000,
        "CUST003": 25000,
    }

    credit_limit = credit_limits.get(customer_id, 20000)
    current_balance = current_balances.get(customer_id, 0)
    available_credit = credit_limit - current_balance

    approved = order_total <= available_credit

    result = {
        "approved": approved,
        "credit_limit": credit_limit,
        "current_balance": current_balance,
        "available_credit": available_credit,
        "order_total": order_total,
        "message": "موافق على الطلب" if approved else "تجاوز حد الائتمان",
    }

    logger.info(
        "credit_verification",
        customer_id=customer_id,
        approved=approved,
        latency_ms=int(latency * 1000),
    )

    return result


async def process_payment(customer_id: str, amount: float) -> dict[str, Any]:
    """Simulate payment processing API call.

    Args:
        customer_id: Customer ID
        amount: Payment amount

    Returns:
        Payment result

    Note:
        Simulates 200-300ms payment gateway latency
    """
    latency = random.uniform(0.20, 0.30)
    await asyncio.sleep(latency)

    # 95% success rate
    success = random.random() < 0.95

    transaction_id = (
        f"TXN{datetime.now().strftime('%Y%m%d%H%M%S')}{random.randint(100, 999)}"
    )

    result = {
        "success": success,
        "transaction_id": transaction_id if success else None,
        "amount": amount,
        "customer_id": customer_id,
        "timestamp": datetime.now().isoformat(),
        "message": "تمت العملية بنجاح" if success else "فشلت عملية الدفع",
    }

    logger.info(
        "payment_processing",
        customer_id=customer_id,
        success=success,
        latency_ms=int(latency * 1000),
    )

    return result


# ============================================
# MOCK DELIVERY TRACKING
# ============================================


async def estimate_delivery(
    customer_address: str, warehouse: str = "القاهرة"
) -> dict[str, Any]:
    """Simulate delivery estimation API call.

    Args:
        customer_address: Customer delivery address
        warehouse: Warehouse location

    Returns:
        Delivery estimation

    Note:
        Simulates 150-250ms external API latency
    """
    latency = random.uniform(0.15, 0.25)
    await asyncio.sleep(latency)

    # Random delivery estimation
    delivery_days = random.randint(1, 3)
    estimated_date = (datetime.now() + timedelta(days=delivery_days)).strftime(
        "%Y-%m-%d"
    )

    result = {
        "estimated_date": estimated_date,
        "delivery_days": delivery_days,
        "warehouse": warehouse,
        "delivery_fee": random.choice([0, 50, 100]),  # Free, 50, or 100 EGP
        "time_slot": random.choice(["صباحا (8-12)", "ظهرا (12-4)", "مساء (4-8)"]),
    }

    logger.info(
        "delivery_estimation",
        delivery_days=delivery_days,
        latency_ms=int(latency * 1000),
    )

    return result


async def track_order(order_id: str) -> dict[str, Any]:
    """Simulate order tracking API call.

    Args:
        order_id: Order ID

    Returns:
        Order tracking information

    Note:
        Simulates 100-180ms external API latency
    """
    latency = random.uniform(0.10, 0.18)
    await asyncio.sleep(latency)

    statuses = [
        {"status": "pending", "message": "جاري تجهيز الطلب"},
        {"status": "processing", "message": "جاري التحضير في المستودع"},
        {"status": "shipped", "message": "تم الشحن - في الطريق"},
        {"status": "delivered", "message": "تم التسليم بنجاح"},
    ]

    status_info = random.choice(statuses)

    result = {
        "order_id": order_id,
        "status": status_info["status"],
        "message": status_info["message"],
        "last_updated": datetime.now().isoformat(),
        "driver_name": "محمد السائق" if status_info["status"] == "shipped" else None,
        "driver_phone": "01234567890" if status_info["status"] == "shipped" else None,
    }

    logger.info(
        "order_tracking",
        order_id=order_id,
        status=status_info["status"],
        latency_ms=int(latency * 1000),
    )

    return result


# ============================================
# MOCK INVENTORY MANAGEMENT
# ============================================


async def reserve_inventory(product_id: str, quantity: int) -> dict[str, Any]:
    """Simulate inventory reservation API call.

    Args:
        product_id: Product ID
        quantity: Quantity to reserve

    Returns:
        Reservation result

    Note:
        Simulates 80-140ms external API latency
    """
    latency = random.uniform(0.08, 0.14)
    await asyncio.sleep(latency)

    # 90% success rate
    success = random.random() < 0.90

    reservation_id = (
        f"RSV{datetime.now().strftime('%Y%m%d%H%M%S')}{random.randint(100, 999)}"
        if success
        else None
    )

    result = {
        "success": success,
        "reservation_id": reservation_id,
        "product_id": product_id,
        "quantity": quantity,
        "expires_at": (
            (datetime.now() + timedelta(minutes=15)).isoformat() if success else None
        ),
        "message": "تم الحجز بنجاح" if success else "الكمية غير متوفرة",
    }

    logger.info(
        "inventory_reservation",
        product_id=product_id,
        success=success,
        latency_ms=int(latency * 1000),
    )

    return result
