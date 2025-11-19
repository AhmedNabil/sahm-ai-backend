"""Create order tool for orders agent."""

from typing import Annotated, Any
from datetime import datetime, timedelta
from langchain_core.tools import InjectedToolCallId, tool
from langchain_core.messages import ToolMessage
from langgraph.types import Command


@tool(parse_docstring=True)
async def create_order(
    customer_id: str,
    items: list[dict[str, Any]],
    tool_call_id: Annotated[str, InjectedToolCallId],
) -> Command:
    """Create a new order in the system.

    Args:
        customer_id: Customer phone number or ID
        items: List of order items, each item should contain product, quantity, and unit_price keys
        tool_call_id: The ID of the tool call (injected automatically)

    Returns:
        Command object with state updates including order details and cleared cart
    """
    try:
        # Calculate order totals
        subtotal = sum(
            item.get("unit_price", 0) * item.get("quantity", 0) for item in items
        )

        # Apply customer discount (mock - should come from customer segment)
        discount_percent = 12  # VIP discount
        discount_amount = subtotal * (discount_percent / 100)
        total = subtotal - discount_amount

        # Generate order ID
        order_id = f"ORD{datetime.now().strftime('%Y%m%d%H%M%S')}"

        # Calculate delivery date (next business day)
        delivery_date = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")

        order_details = {
            "order_id": order_id,
            "customer_id": customer_id,
            "items": items,
            "subtotal": subtotal,
            "discount_percent": discount_percent,
            "discount_amount": discount_amount,
            "total": total,
            "currency": "EGP",
            "status": "confirmed",
            "delivery_date": delivery_date,
            "delivery_slot": "8:00 ص - 12:00 م",
            "created_at": datetime.now().isoformat(),
        }

        # TODO: Save to database

        message = f"""✅ تم تأكيد الطلب بنجاح!

📋 **رقم الطلب:** {order_id}
💵 **الإجمالي قبل الخصم:** {subtotal:.2f} جنيه
🎉 **الخصم ({discount_percent}%):** -{discount_amount:.2f} جنيه
💰 **المطلوب:** {total:.2f} جنيه

🚚 **موعد التوصيل:** {delivery_date} ({order_details['delivery_slot']})

شكراً لتعاملك معانا! 🙏"""

        return Command(
            update={
                "current_order_id": order_id,
                "order_status": "confirmed",
                "cart_items": [],  # Clear cart after order
                "subtotal": 0.0,
                "discount": discount_amount,
                "total": 0.0,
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
                        content=f"حدث خطأ في إنشاء الطلب: {str(e)}",
                        tool_call_id=tool_call_id,
                    )
                ]
            }
        )
