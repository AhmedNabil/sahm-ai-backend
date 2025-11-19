"""Customer status analysis for proactive intelligence."""

from datetime import datetime
from src.agents.dairy_agent.context import CustomerInfo, CustomerStatus


def analyze_customer_status(customer_info: CustomerInfo) -> CustomerStatus:
    """
    تحليل وضع العميل - أداة استباقية
    Analyzes customer status for proactive suggestions

    Args:
        customer_info: Customer information object

    Returns:
        CustomerStatus with calculated intelligence data
    """
    if not customer_info.last_order_date:
        return CustomerStatus(
            days_since_last_order=None,
            calculated_stock_level=100,  # New customer
            customer_tier="bronze",
            is_new_customer=True,
        )

    # Calculate days since last order
    try:
        last_order = datetime.strptime(customer_info.last_order_date, "%Y-%m-%d")
        days_since = (datetime.now() - last_order).days
    except:
        days_since = 0

    # Determine customer tier based on order history
    total_orders = customer_info.total_orders_count
    if total_orders >= 10:
        tier = "platinum"
    elif total_orders >= 5:
        tier = "gold"
    elif total_orders >= 2:
        tier = "silver"
    else:
        tier = "bronze"

    # Estimate stock level (simple heuristic)
    # Assume 14 days average reorder cycle
    if days_since >= 20:
        stock_level = 0  # Likely out of stock
    elif days_since >= 14:
        stock_level = 10
    elif days_since >= 7:
        stock_level = 30
    else:
        stock_level = 70

    return CustomerStatus(
        days_since_last_order=days_since,
        calculated_stock_level=stock_level,
        customer_tier=tier,
        is_new_customer=total_orders == 0,
        average_reorder_days=14,
        low_stock_items=(["لبن كامل الدسم", "عصير برتقال"] if stock_level < 20 else []),
        should_trigger_proactive=days_since >= 14 or stock_level <= 20,
        proactive_message_type="stock_alert" if days_since >= 14 else "standard",
    )
