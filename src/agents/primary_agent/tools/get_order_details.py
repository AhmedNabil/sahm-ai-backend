"""Get order details tool for orders agent."""

from typing import Annotated, Any
from langchain_core.tools import InjectedToolCallId, tool
from langchain_core.messages import ToolMessage
from langgraph.types import Command


@tool(parse_docstring=True)
async def get_order_details(
    order_id: str,
    tool_call_id: Annotated[str, InjectedToolCallId],
) -> Command:
    """Get complete details for a specific order.

    Args:
        order_id: Order ID to retrieve details for
        tool_call_id: The ID of the tool call (injected automatically)

    Returns:
        Command object with state updates including order details
    """
    try:

        # TODO: Replace with actual database query
        # Mock order details
        order_details = {
            "order_id": order_id,
            "order_date": "2024-11-05T10:30:00Z",
            "customer_id": "01012345678",
            "customer_name": "أحمد محمود",
            "business_name": "سوبر ماركت النصر",
            "status": "delivered",
            "status_ar": "تم التوصيل",
            "items": [
                {
                    "product_id": "PROD001",
                    "product_name": "لبن جهينة كامل الدسم",
                    "quantity": 30,
                    "unit": "لتر",
                    "unit_price": 25.0,
                    "subtotal": 750.0,
                },
                {
                    "product_id": "PROD006",
                    "product_name": "زبادي فاكهة",
                    "quantity": 20,
                    "unit": "علبة",
                    "unit_price": 15.0,
                    "subtotal": 300.0,
                },
            ],
            "subtotal": 1050.0,
            "discount": 157.5,
            "discount_percent": 15,
            "delivery_fee": 0.0,
            "total": 892.5,
            "payment_method": "cash_on_delivery",
            "payment_method_ar": "الدفع عند الاستلام",
            "payment_status": "paid",
            "payment_status_ar": "تم الدفع",
            "delivery_address": {
                "area": "المعادي",
                "street": "شارع 15",
                "building": "5",
                "floor": "3",
                "landmark": "بجوار كافيه شيراتون",
            },
            "delivery_date": "2024-11-05T15:45:00Z",
            "notes": "يرجى الاتصال قبل التوصيل",
        }

        total_items = len(order_details["items"])
        total_quantity = sum(item["quantity"] for item in order_details["items"])

        message = f"الطلب {order_id} - {order_details['status_ar']}"
        message += f" - {total_items} منتجات - إجمالي {total_quantity} وحدة"
        message += f" - المبلغ {order_details['total']:.2f} جنيه"

        return Command(
            update={
                "messages": [
                    ToolMessage(
                        content=message,
                        tool_call_id=tool_call_id,
                        artifact=order_details,
                    )
                ],
            }
        )

    except Exception as e:
        return Command(
            update={
                "messages": [
                    ToolMessage(
                        content=f"حدث خطأ في جلب تفاصيل الطلب: {str(e)}",
                        tool_call_id=tool_call_id,
                    )
                ]
            }
        )
