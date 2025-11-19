"""Add to cart tool for orders agent."""

from typing import Annotated
from langchain_core.tools import InjectedToolCallId, tool
from langchain_core.messages import ToolMessage
from langgraph.types import Command


@tool(parse_docstring=True)
async def add_to_cart(
    product_id: str,
    quantity: int,
    tool_call_id: Annotated[str, InjectedToolCallId],
) -> Command:
    """Add a product to the shopping cart.

    Args:
        product_id: Product ID or name to add
        quantity: Quantity to add
        tool_call_id: The ID of the tool call (injected automatically)

    Returns:
        Command object with state updates including cart items and totals
    """
    try:
        # TODO: Replace with actual cart management
        # Mock cart addition
        cart_item = {
            "product_id": product_id,
            "product_name": "لبن جهينة كامل الدسم",
            "quantity": quantity,
            "unit": "لتر",
            "unit_price": 25.0,
            "subtotal": 25.0 * quantity,
        }

        subtotal = cart_item["subtotal"]
        message = f"تم إضافة {quantity} {cart_item['unit']} {cart_item['product_name']} - {subtotal:.2f} جنيه"

        return Command(
            update={
                "cart_items": [cart_item],
                "subtotal": subtotal,
                "total": subtotal,
                "messages": [
                    ToolMessage(
                        content=message,
                        tool_call_id=tool_call_id,
                        artifact={
                            "items": [cart_item],
                            "total_items": 1,
                            "total_quantity": quantity,
                            "subtotal": subtotal,
                            "discount": 0.0,
                            "total": subtotal,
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
                        content=f"حدث خطأ في إضافة المنتج للسلة: {str(e)}",
                        tool_call_id=tool_call_id,
                    )
                ]
            }
        )
