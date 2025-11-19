"""Customer analysis and status tools for dairy agent."""

from typing import Dict, Any, List
from datetime import datetime, timedelta


def analyze_customer_status(customer_id: str) -> Dict[str, Any]:
    """
    تحليل وضع العميل - أداة استباقية
    Returns: days_since_last_order, calculated_stock_level, customer_tier, etc.
    """
    # Mock implementation - replace with actual DB queries
    last_order_date = datetime.now() - timedelta(days=18)

    return {
        "customer_id": customer_id,
        "days_since_last_order": (datetime.now() - last_order_date).days,
        "calculated_stock_level": 15,  # percentage
        "customer_tier": "gold",
        "average_reorder_days": 14,
        "low_stock_items": ["لبن كامل الدسم", "عصير برتقال"],
    }


def calculate_optimal_reorder(previous_orders: List[Dict]) -> int:
    """
    حساب الكمية المثلى للطلب الجديد
    """
    if not previous_orders:
        return 10  # default for new customers

    last_order_qty = previous_orders[-1].get("total_quantity", 10)
    # Suggest 30% increase for upsell
    return int(last_order_qty * 1.3)
