"""Calculate discount tool for promotions agent."""

from typing import Annotated, Any
from langchain_core.tools import InjectedToolCallId, tool
from langchain_core.messages import ToolMessage
from langgraph.types import Command


@tool(parse_docstring=True)
async def calculate_discount(
    cart_items: list[dict[str, Any]],
    promo_id: str = "",
    customer_segment: str = "Regular",
    tool_call_id: Annotated[str, InjectedToolCallId] = "",
) -> Command:
    """Calculate applicable discounts for cart items.

    Args:
        cart_items: List of items in cart with product, quantity, unit_price keys
        promo_id: Optional specific promotion to apply
        customer_segment: Customer segment for applicable discounts (VIP, Premium, Regular)
        tool_call_id: The ID of the tool call (injected automatically)

    Returns:
        Command object with state updates including discount breakdown
    """
    try:

        # Calculate subtotal
        subtotal = sum(
            item.get("unit_price", 0) * item.get("quantity", 0) for item in cart_items
        )

        # TODO: Replace with actual discount calculation engine
        # Mock discount calculation
        discounts_applied = []
        total_discount = 0.0

        # Segment-based discount
        segment_discounts = {
            "VIP": 15,
            "Premium": 10,
            "Regular": 5,
        }

        if customer_segment in segment_discounts:
            segment_discount_percent = segment_discounts[customer_segment]
            segment_discount_amount = subtotal * (segment_discount_percent / 100)
            total_discount += segment_discount_amount
            discounts_applied.append(
                {
                    "type": "segment_discount",
                    "name": f"خصم شريحة {customer_segment}",
                    "percent": segment_discount_percent,
                    "amount": segment_discount_amount,
                }
            )

        # Bulk order discount (if order > 1000 EGP)
        if subtotal > 1000:
            bulk_discount = 100.0
            total_discount += bulk_discount
            discounts_applied.append(
                {
                    "type": "bulk_discount",
                    "name": "خصم الطلبات الكبيرة",
                    "amount": bulk_discount,
                }
            )

        final_total = subtotal - total_discount
        savings_percent = (total_discount / subtotal * 100) if subtotal > 0 else 0

        discount_breakdown = {
            "subtotal": subtotal,
            "discounts_applied": discounts_applied,
            "total_discount": total_discount,
            "final_total": final_total,
            "savings_percent": savings_percent,
        }

        message = f"الإجمالي قبل الخصم: {subtotal:.2f} جنيه"
        message += f" - الخصم: {total_discount:.2f} جنيه ({savings_percent:.1f}%)"
        message += f" - المبلغ النهائي: {final_total:.2f} جنيه"

        return Command(
            update={
                "discount": total_discount,
                "subtotal": subtotal,
                "total": final_total,
                "promotions_applied": discounts_applied,
                "messages": [
                    ToolMessage(
                        content=message,
                        tool_call_id=tool_call_id,
                        artifact=discount_breakdown,
                    )
                ],
            }
        )

    except Exception as e:
        return Command(
            update={
                "messages": [
                    ToolMessage(
                        content=f"حدث خطأ في حساب الخصم: {str(e)}",
                        tool_call_id=tool_call_id,
                    )
                ]
            }
        )
