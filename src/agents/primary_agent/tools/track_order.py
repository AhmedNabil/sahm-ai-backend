"""Track order tool for orders agent."""

from typing import Annotated, Any
from datetime import datetime, timedelta
from langchain_core.tools import InjectedToolCallId, tool
from langchain_core.messages import ToolMessage
from langgraph.types import Command


@tool(parse_docstring=True)
async def track_order(
    order_id: str,
    tool_call_id: Annotated[str, InjectedToolCallId],
) -> Command:
    """Track order status and delivery information.

    Args:
        order_id: Order ID to track
        tool_call_id: The ID of the tool call (injected automatically)

    Returns:
        Command object with state updates including tracking details
    """
    try:

        # TODO: Replace with actual tracking API
        # Mock order tracking
        tracking_data = {
            "order_id": order_id,
            "status": "in_delivery",
            "status_ar": "قيد التوصيل",
            "order_date": "2024-11-12T08:30:00Z",
            "estimated_delivery": "2024-11-12T14:00:00Z",
            "driver_name": "محمد أحمد",
            "driver_phone": "01012345678",
            "vehicle_number": "ABC 1234",
            "current_location": "المعادي - شارع 9",
            "timeline": [
                {
                    "status": "pending",
                    "status_ar": "قيد المراجعة",
                    "timestamp": "2024-11-12T08:30:00Z",
                    "completed": True,
                },
                {
                    "status": "confirmed",
                    "status_ar": "تم التأكيد",
                    "timestamp": "2024-11-12T09:00:00Z",
                    "completed": True,
                },
                {
                    "status": "preparing",
                    "status_ar": "قيد التجهيز",
                    "timestamp": "2024-11-12T10:00:00Z",
                    "completed": True,
                },
                {
                    "status": "in_delivery",
                    "status_ar": "قيد التوصيل",
                    "timestamp": "2024-11-12T12:00:00Z",
                    "completed": True,
                },
                {
                    "status": "delivered",
                    "status_ar": "تم التوصيل",
                    "timestamp": None,
                    "completed": False,
                },
            ],
            "delivery_address": {
                "area": "المعادي",
                "street": "شارع 15",
                "building": "5",
                "floor": "3",
            },
        }

        message = f"الطلب {order_id} - {tracking_data['status_ar']}"
        message += f" - السائق: {tracking_data['driver_name']}"
        message += f" - الموقع الحالي: {tracking_data['current_location']}"

        return Command(
            update={
                "order_status": tracking_data["status"],
                "messages": [
                    ToolMessage(
                        content=message,
                        tool_call_id=tool_call_id,
                        artifact=tracking_data,
                    )
                ],
            }
        )

    except Exception as e:
        return Command(
            update={
                "messages": [
                    ToolMessage(
                        content=f"حدث خطأ في تتبع الطلب: {str(e)}",
                        tool_call_id=tool_call_id,
                    )
                ]
            }
        )
