"""Update cart quantity tool for orders agent."""

from typing import Annotated
from langchain_core.tools import InjectedToolCallId, tool
from langchain_core.messages import ToolMessage
from langgraph.types import Command


@tool(parse_docstring=True)
async def update_cart_quantity(
    product_id: str,
    new_quantity: int,
    tool_call_id: Annotated[str, InjectedToolCallId],
) -> Command:
    """Update the quantity of a product in the cart.

    Args:
        product_id: Product ID or name to update
        new_quantity: New quantity (0 will remove the item)
        tool_call_id: The ID of the tool call (injected automatically)

    Returns:
        Command object with state updates for updated cart
    """
    try:
        # TODO: Replace with actual cart management
        # Mock quantity update
        updated_item = {
            "product_id": product_id,
            "product_name": "لبن جهينة كامل الدسم",
            "old_quantity": 30,
            "new_quantity": new_quantity,
            "unit": "لتر",
            "unit_price": 25.0,
            "old_subtotal": 750.0,
            "new_subtotal": 25.0 * new_quantity,
            "difference": (25.0 * new_quantity) - 750.0,
        }

        if new_quantity == 0:
            message = f"تم حذف {updated_item['product_name']} من السلة"
            cart_items = []
            subtotal = 0.0
        else:
            change = "زيادة" if updated_item["difference"] > 0 else "تقليل"
            message = f"تم {change} كمية {updated_item['product_name']} من {updated_item['old_quantity']} إلى {new_quantity} {updated_item['unit']}"
            cart_items = [
                {
                    "product_id": product_id,
                    "product_name": updated_item["product_name"],
                    "quantity": new_quantity,
                    "unit_price": updated_item["unit_price"],
                    "subtotal": updated_item["new_subtotal"],
                }
            ]
            subtotal = updated_item["new_subtotal"]

        return Command(
            update={
                "cart_items": cart_items,
                "subtotal": subtotal,
                "total": subtotal,
                "messages": [
                    ToolMessage(
                        content=message,
                        tool_call_id=tool_call_id,
                        artifact={
                            "items": cart_items,
                            "total_items": 1 if new_quantity > 0 else 0,
                            "total_quantity": new_quantity,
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
                        content=f"حدث خطأ في تحديث الكمية: {str(e)}",
                        tool_call_id=tool_call_id,
                    )
                ]
            }
        )
