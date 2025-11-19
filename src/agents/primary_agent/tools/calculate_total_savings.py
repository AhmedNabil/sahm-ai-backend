"""Calculate total savings tool for promotions agent."""

from typing import Annotated, Any
from langchain_core.tools import InjectedToolCallId, tool
from langchain_core.messages import ToolMessage
from langgraph.types import Command


@tool(parse_docstring=True)
async def calculate_total_savings(
    original_total: float,
    discounted_total: float,
    tool_call_id: Annotated[str, InjectedToolCallId],
) -> Command:
    """Calculate total savings from all discounts applied.

    Args:
        original_total: Original cart total before any discounts
        discounted_total: Final total after all discounts applied
        tool_call_id: The ID of the tool call (injected automatically)

    Returns:
        Command object with state updates including savings details
    """
    try:

        # Calculate savings
        total_savings = original_total - discounted_total
        savings_percent = (
            (total_savings / original_total * 100) if original_total > 0 else 0
        )

        # TODO: Add comparison with historical orders for this customer
        # Mock savings comparison
        savings_details = {
            "original_total": original_total,
            "discounted_total": discounted_total,
            "total_savings": total_savings,
            "savings_percent": savings_percent,
            "comparison": {
                "vs_last_order": {
                    "last_order_savings": 120.0,
                    "current_savings": total_savings,
                    "difference": total_savings - 120.0,
                    "better": total_savings > 120.0,
                },
                "vs_avg_savings": {
                    "avg_savings": 150.0,
                    "current_savings": total_savings,
                    "difference": total_savings - 150.0,
                    "better": total_savings > 150.0,
                },
            },
            "breakdown": {
                "segment_discount": 157.5,
                "bulk_discount": 100.0,
                "promo_code_discount": 0.0,
                "free_shipping": 0.0,
            },
        }

        message = f"وفرت {total_savings:.2f} جنيه ({savings_percent:.1f}%)"
        message += f" - كنت هتدفع {original_total:.2f} جنيه"
        message += f" - دلوقتي هتدفع {discounted_total:.2f} جنيه"

        return Command(
            update={
                "subtotal": original_total,
                "discount": total_savings,
                "total": discounted_total,
                "messages": [
                    ToolMessage(
                        content=message,
                        tool_call_id=tool_call_id,
                        artifact=savings_details,
                    )
                ],
            }
        )

    except Exception as e:
        return Command(
            update={
                "messages": [
                    ToolMessage(
                        content=f"حدث خطأ في حساب التوفير: {str(e)}",
                        tool_call_id=tool_call_id,
                    )
                ]
            }
        )
