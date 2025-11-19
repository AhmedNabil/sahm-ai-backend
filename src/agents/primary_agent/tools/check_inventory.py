"""Check inventory tool for products agent."""

import asyncio
from typing import Annotated, Any
from langchain_core.tools import InjectedToolCallId, tool
from langchain_core.messages import ToolMessage
from langgraph.types import Command


@tool(parse_docstring=True)
async def check_inventory(
    product_name: str,
    tool_call_id: Annotated[str, InjectedToolCallId],
) -> Command:
    """Check product availability and stock levels.

    Args:
        product_name: Name of the product to check (e.g., "لبن جهينة", "عصير بيتي")
        tool_call_id: The ID of the tool call (injected automatically)

    Returns:
        Command object with state updates including inventory details
    """
    try:

        # TODO: Replace with actual inventory API call
        # Simulate inventory check
        await asyncio.sleep(0.1)

        # Mock inventory data
        inventory_data = {
            "product_name": product_name,
            "in_stock": True,
            "quantity_available": 250,
            "unit": "كرتونة",
            "warehouse": "القاهرة الرئيسي",
            "last_updated": "2024-11-12T10:30:00Z",
        }

        if inventory_data["in_stock"]:
            message = f"✅ {product_name} متوفر! عندنا {inventory_data['quantity_available']} {inventory_data['unit']} في المخزن."
        else:
            message = f"❌ {product_name} غير متوفر حالياً. سيتوفر خلال 2-3 أيام."

        return Command(
            update={
                "messages": [
                    ToolMessage(
                        content=message,
                        tool_call_id=tool_call_id,
                        artifact=inventory_data,
                    )
                ],
            }
        )

    except Exception as e:
        return Command(
            update={
                "messages": [
                    ToolMessage(
                        content=f"حدث خطأ في التحقق من المخزون: {str(e)}",
                        tool_call_id=tool_call_id,
                    )
                ]
            }
        )
