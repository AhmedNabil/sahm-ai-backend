"""Discount calculation tools for dairy agent."""

from typing import Dict, List


def get_all_applicable_discounts(
    customer_tier: str, order_total: float, order_quantity: int
) -> List[Dict]:
    """
    جلب كل الخصومات المتاحة
    """
    discounts = []

    # Tier-based discount
    tier_discounts = {"bronze": 5, "silver": 10, "gold": 12, "platinum": 15}
    discounts.append(
        {
            "type": "tier_discount",
            "value": tier_discounts.get(customer_tier, 5),
            "reason": f"خصم عميل {customer_tier}",
        }
    )

    # Quantity discount
    if order_quantity >= 50:
        discounts.append({"type": "bulk", "value": 18, "reason": "خصم كمية كبيرة"})
    elif order_quantity >= 30:
        discounts.append({"type": "bulk", "value": 15, "reason": "خصم كمية متوسطة"})

    # Value discount
    if order_total >= 2000:
        discounts.append({"type": "value", "value": 20, "reason": "خصم قيمة عالية"})

    return discounts
