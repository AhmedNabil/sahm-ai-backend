"""Order management and preparation tools for dairy agent."""

from typing import Dict, Any, List


def prepare_draft_order_from_history(customer_id: str) -> Dict[str, Any]:
    """
    تحضير أوردر مقترح based on التاريخ - أداة استباقية
    """
    # Mock - get from previous orders
    return {
        "suggested_items": [
            {"product": "لبن كامل الدسم", "quantity": 20},
            {"product": "عصير برتقال", "quantity": 10},
        ],
        "total_quantity": 30,
        "estimated_total": 1500,
        "suggested_discount": 15,
    }


def add_complementary_product_tentatively(order_items: List[Dict]) -> Dict:
    """
    إضافة منتج تكميلي بشكل مؤقت
    """
    # Logic to find complementary products
    complementary_map = {"لبن كامل الدسم": "زبادي", "عصير برتقال": "عصير مانجو"}

    for item in order_items:
        if item["product"] in complementary_map:
            return {
                "product": complementary_map[item["product"]],
                "quantity": 1,
                "tentative": True,
            }

    return None
