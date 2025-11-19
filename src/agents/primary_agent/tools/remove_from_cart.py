"""Remove from cart tool for orders agent."""

from typing import Annotated
from langchain_core.tools import InjectedToolCallId, tool
from langchain_core.messages import ToolMessage
from langgraph.types import Command


@tool(parse_docstring=True)
async def remove_from_cart(
    product_id: str,
    tool_call_id: Annotated[str, InjectedToolCallId],
) -> Command:
    """Remove a product from the shopping cart.

    Args:
        product_id: Product ID or name to remove
        tool_call_id: The ID of the tool call (injected automatically)

    Returns:
        Command object with state updates for empty cart
    """
    try:
        # TODO: Replace with actual cart management
        # Mock cart removal
        removed_item = {
            "product_id": product_id,
            "product_name": "لبن جهينة كامل الدسم",
            "quantity": 30,
            "subtotal": 750.0,
        }

        message = f"تم حذف {removed_item['product_name']} من السلة"

        return Command(
            update={
                "cart_items": [],
                "subtotal": 0.0,
                "total": 0.0,
                "messages": [
                    ToolMessage(
                        content=message,
                        tool_call_id=tool_call_id,
                        artifact={
                            "items": [],
                            "total_items": 0,
                            "total_quantity": 0,
                            "subtotal": 0.0,
                            "discount": 0.0,
                            "total": 0.0,
                        },
                    )
                ],
            }
        )

    except Exception as e:
        return Command(
            update={
                "messages": [
                    ToolMessage(
                        content=f"حدث خطأ في حذف المنتج من السلة: {str(e)}",
                        tool_call_id=tool_call_id,
                    )
                ]
            }
        )
