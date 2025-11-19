"""Get recent orders tool for classifier agent."""

from typing import Annotated
from datetime import datetime, timedelta
from langchain_core.tools import InjectedToolCallId, tool
from langchain_core.messages import ToolMessage
from langgraph.types import Command


@tool(parse_docstring=True)
async def get_recent_orders(
    customer_id: str,
    limit: int = 5,
    tool_call_id: Annotated[str, InjectedToolCallId] = "",
) -> Command:
    """Get customer's recent orders from database.

    Args:
        customer_id: Customer phone number or ID
        limit: Maximum number of orders to return (default: 5)
        tool_call_id: The ID of the tool call (injected automatically)

    Returns:
        Command object with state updates including order history
    """
    try:

        # TODO: Replace with actual database query
        # Mock recent orders
        recent_orders = [
            {
                "order_id": "ORD2024-1105-001",
                "date": "2024-11-05",
                "items": [
                    {
                        "product": "لبن جهينة كامل الدسم",
                        "quantity": 30,
                        "unit_price": 25,
                    },
                    {"product": "زبادي فاكهة", "quantity": 20, "unit_price": 15},
                ],
                "subtotal": 1050.0,
                "discount": 157.5,
                "total": 892.5,
                "status": "delivered",
            },
            {
                "order_id": "ORD2024-1028-002",
                "date": "2024-10-28",
                "items": [
                    {"product": "عصير بيتي برتقال", "quantity": 25, "unit_price": 35},
                    {"product": "لبن رايب", "quantity": 15, "unit_price": 20},
                ],
                "subtotal": 1175.0,
                "discount": 176.25,
                "total": 998.75,
                "status": "delivered",
            },
            {
                "order_id": "ORD2024-1020-003",
                "date": "2024-10-20",
                "items": [
                    {"product": "جبنة بيضا", "quantity": 10, "unit_price": 45},
                    {"product": "قشطة", "quantity": 8, "unit_price": 40},
                ],
                "subtotal": 770.0,
                "discount": 115.5,
                "total": 654.5,
                "status": "delivered",
            },
        ][:limit]

        total_orders = len(recent_orders)
        total_value = sum(order["total"] for order in recent_orders)
        avg_value = total_value / total_orders if total_orders > 0 else 0

        message = f"آخر {total_orders} طلبات - إجمالي {total_value:,.0f} جنيه - متوسط {avg_value:,.0f} جنيه"

        return Command(
            update={
                "order_history": recent_orders,
                "last_order": recent_orders[0] if recent_orders else None,
                "total_orders": total_orders,
                "messages": [
                    ToolMessage(
                        content=message,
                        tool_call_id=tool_call_id,
                        artifact=recent_orders,
                    )
                ],
            }
        )

    except Exception as e:
        return Command(
            update={
                "messages": [
                    ToolMessage(
                        content=f"حدث خطأ في جلب الطلبات الأخيرة: {str(e)}",
                        tool_call_id=tool_call_id,
                    )
                ]
            }
        )
