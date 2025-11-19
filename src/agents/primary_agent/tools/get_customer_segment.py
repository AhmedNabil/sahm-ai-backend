"""Get customer segment tool for classifier agent."""

from typing import Annotated, Any
from langchain_core.tools import InjectedToolCallId, tool
from langchain_core.messages import ToolMessage
from langgraph.types import Command


@tool(parse_docstring=True)
async def get_customer_segment(
    customer_id: str,
    tool_call_id: Annotated[str, InjectedToolCallId],
) -> Command:
    """Get customer segment based on order history and spending.

    Args:
        customer_id: Customer phone number or ID
        tool_call_id: The ID of the tool call (injected automatically)

    Returns:
        Command object with state updates including customer segment
    """
    try:

        # TODO: Replace with actual database query
        # Mock segment calculation based on order history
        segment_data = {
            "customer_id": customer_id,
            "segment": "VIP",
            "tier_level": 3,
            "total_spent": 125000.0,
            "total_orders": 48,
            "avg_order_value": 2604.17,
            "last_order_date": "2024-11-05",
            "join_date": "2023-03-15",
            "benefits": [
                "خصم 15% على كل الطلبات",
                "شحن مجاني",
                "أولوية في التوصيل",
                "عروض حصرية",
            ],
        }

        segment_name = segment_data["segment"]
        total_orders = segment_data["total_orders"]
        total_spent = segment_data["total_spent"]

        message = f"العميل في شريحة {segment_name} - {total_orders} طلب - إجمالي {total_spent:,.0f} جنيه"

        return Command(
            update={
                "customer_segment": segment_name,
                "total_orders": total_orders,
                "messages": [
                    ToolMessage(
                        content=message,
                        tool_call_id=tool_call_id,
                        artifact=segment_data,
                    )
                ],
            }
        )

    except Exception as e:
        return Command(
            update={
                "messages": [
                    ToolMessage(
                        content=f"حدث خطأ في تحديد شريحة العميل: {str(e)}",
                        tool_call_id=tool_call_id,
                    )
                ]
            }
        )
