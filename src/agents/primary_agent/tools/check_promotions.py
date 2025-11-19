"""Check promotions tool for promotions agent."""

from typing import Annotated
from datetime import datetime, timedelta
from langchain_core.tools import InjectedToolCallId, tool
from langchain_core.messages import ToolMessage
from langgraph.types import Command


@tool(parse_docstring=True)
async def check_promotions(
    customer_segment: str,
    tool_call_id: Annotated[str, InjectedToolCallId],
) -> Command:
    """Check available promotions for customer segment.

    Args:
        customer_segment: Customer segment (VIP, Premium, Regular)
        tool_call_id: The ID of the tool call (injected automatically)

    Returns:
        Command object with state updates including available promotions
    """
    try:
        # TODO: Fetch from database
        # Mock promotions data
        base_promotions = [
            {
                "id": "PROMO001",
                "title": "خصم 15% على الألبان",
                "description": "خصم على كل أنواع اللبن",
                "category": "ألبان",
                "discount_percent": 15,
                "min_quantity": 50,
                "valid_until": (datetime.now() + timedelta(days=7)).strftime(
                    "%Y-%m-%d"
                ),
                "days_remaining": 7,
            },
            {
                "id": "PROMO002",
                "title": "اشتري 3 واحصل على 1 مجاناً",
                "description": "على كل أنواع العصاير",
                "category": "عصاير",
                "type": "buy_x_get_y",
                "buy": 3,
                "get": 1,
                "valid_until": (datetime.now() + timedelta(days=5)).strftime(
                    "%Y-%m-%d"
                ),
                "days_remaining": 5,
            },
        ]

        # Add segment-specific promotions
        if customer_segment == "VIP":
            base_promotions.append(
                {
                    "id": "PROMO_VIP",
                    "title": "خصم VIP الخاص",
                    "description": "12% على كل المنتجات طول السنة",
                    "discount_percent": 12,
                    "permanent": True,
                }
            )
        elif customer_segment == "Premium":
            base_promotions.append(
                {
                    "id": "PROMO_PREMIUM",
                    "title": "خصم Premium",
                    "description": "10% على كل المنتجات",
                    "discount_percent": 10,
                    "permanent": True,
                }
            )

        # Format message
        message = f"🎉 العروض المتاحة ليك كعميل {customer_segment}:\n\n"
        for idx, promo in enumerate(base_promotions, 1):
            message += f"{idx}. **{promo['title']}**\n"
            message += f"   {promo['description']}\n"
            if not promo.get("permanent"):
                message += f"   صالح لـ {promo.get('days_remaining', 0)} يوم\n"
            message += "\n"

        return Command(
            update={
                "promotions_applied": base_promotions,
                "messages": [
                    ToolMessage(
                        content=message,
                        tool_call_id=tool_call_id,
                        artifact=base_promotions,
                    )
                ],
            }
        )

    except Exception as e:
        return Command(
            update={
                "messages": [
                    ToolMessage(
                        content=f"حدث خطأ في جلب العروض: {str(e)}",
                        tool_call_id=tool_call_id,
                    )
                ]
            }
        )
