"""Get product pricing tool for products agent."""

from typing import Annotated, Any
from langchain_core.tools import InjectedToolCallId, tool
from langchain_core.messages import ToolMessage
from langgraph.types import Command


@tool(parse_docstring=True)
async def get_product_pricing(
    product_id: str,
    quantity: int = 1,
    tool_call_id: Annotated[str, InjectedToolCallId] = "",
) -> Command:
    """Get detailed pricing for a product including bulk discounts.

    Args:
        product_id: Product ID or name
        quantity: Quantity to calculate price for (affects bulk discount)
        tool_call_id: The ID of the tool call (injected automatically)

    Returns:
        Command object with state updates including pricing details
    """
    try:

        # TODO: Replace with actual pricing API
        # Mock pricing data with bulk discount tiers
        pricing_data = {
            "product_id": product_id,
            "product_name": "لبن جهينة كامل الدسم",
            "base_price": 25.0,
            "quantity": quantity,
            "unit": "لتر",
            "bulk_discounts": [
                {"min_qty": 50, "discount_percent": 5, "price_per_unit": 23.75},
                {"min_qty": 100, "discount_percent": 10, "price_per_unit": 22.50},
                {"min_qty": 200, "discount_percent": 15, "price_per_unit": 21.25},
            ],
            "current_discount": 0,
            "unit_price": 25.0,
            "subtotal": 0.0,
            "savings": 0.0,
        }

        # Apply bulk discount if applicable
        for tier in pricing_data["bulk_discounts"]:
            if quantity >= tier["min_qty"]:
                pricing_data["current_discount"] = tier["discount_percent"]
                pricing_data["unit_price"] = tier["price_per_unit"]

        pricing_data["subtotal"] = pricing_data["unit_price"] * quantity
        pricing_data["savings"] = (
            pricing_data["base_price"] - pricing_data["unit_price"]
        ) * quantity

        message = f"{pricing_data['product_name']} - {quantity} {pricing_data['unit']}"
        if pricing_data["current_discount"] > 0:
            message += f" - خصم {pricing_data['current_discount']}% - السعر {pricing_data['unit_price']:.2f} جنيه"
            message += f" - توفير {pricing_data['savings']:.2f} جنيه"
        else:
            message += f" - السعر {pricing_data['base_price']:.2f} جنيه"

        return Command(
            update={
                "messages": [
                    ToolMessage(
                        content=message,
                        tool_call_id=tool_call_id,
                        artifact=pricing_data,
                    )
                ],
            }
        )

    except Exception as e:
        return Command(
            update={
                "messages": [
                    ToolMessage(
                        content=f"حدث خطأ في جلب الأسعار: {str(e)}",
                        tool_call_id=tool_call_id,
                    )
                ]
            }
        )
