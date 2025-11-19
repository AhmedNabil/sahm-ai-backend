"""Get active promotions tool for promotions agent."""

from typing import Annotated
from datetime import datetime, timedelta
from langchain_core.tools import InjectedToolCallId, tool
from langchain_core.messages import ToolMessage
from langgraph.types import Command


@tool(parse_docstring=True)
async def get_active_promo(
    customer_segment: str = "",
    category: str = "",
    tool_call_id: Annotated[str, InjectedToolCallId] = "",
) -> Command:
    """Get all active promotions available now.

    Args:
        customer_segment: Optional filter by customer segment (VIP, Premium, Regular)
        category: Optional filter by product category (ألبان، عصاير، جبن)
        tool_call_id: The ID of the tool call (injected automatically)

    Returns:
        Command object with state updates including active promotions
    """
    try:
        # TODO: Replace with actual promotions API/database
        # Mock active promotions
        all_promotions = [
            {
                "promo_id": "PROMO001",
                "title": "خصم 15% على الألبان",
                "description": "خصم على كل أنواع اللبن",
                "discount_type": "percentage",
                "discount_value": 15,
                "category": "ألبان",
                "segments": ["VIP", "Premium"],
                "min_quantity": 20,
                "start_date": "2024-11-01",
                "end_date": "2024-11-30",
                "active": True,
            },
            {
                "promo_id": "PROMO002",
                "title": "عصير بيتي - اشتري 10 واحصل على 2 مجاناً",
                "description": "عرض خاص على عصير بيتي بجميع النكهات",
                "discount_type": "buy_x_get_y",
                "buy_quantity": 10,
                "get_quantity": 2,
                "category": "عصائر",
                "segments": ["VIP", "Premium", "Regular"],
                "min_quantity": 10,
                "start_date": "2024-11-10",
                "end_date": "2024-11-20",
                "active": True,
            },
            {
                "promo_id": "PROMO003",
                "title": "خصم 100 جنيه على طلبات أكثر من 1000 جنيه",
                "description": "خصم فوري للطلبات الكبيرة",
                "discount_type": "fixed_amount",
                "discount_value": 100,
                "category": "",
                "segments": ["VIP", "Premium", "Regular"],
                "min_order_value": 1000,
                "start_date": "2024-11-01",
                "end_date": "2024-12-31",
                "active": True,
            },
            {
                "promo_id": "PROMO004",
                "title": "شحن مجاني للعملاء VIP",
                "description": "توصيل مجاني على جميع الطلبات",
                "discount_type": "free_shipping",
                "discount_value": 0,
                "category": "",
                "segments": ["VIP"],
                "min_quantity": 1,
                "start_date": "2024-01-01",
                "end_date": "2024-12-31",
                "active": True,
            },
        ]

        # Filter by customer segment
        results = all_promotions
        if customer_segment:
            results = [p for p in results if customer_segment in p["segments"]]

        # Filter by category
        if category:
            results = [
                p for p in results if p["category"] == category or p["category"] == ""
            ]

        total_promos = len(results)
        message = f"متاح {total_promos} عرض"
        if customer_segment:
            message += f" لشريحة {customer_segment}"
        if category:
            message += f" في فئة {category}"

        return Command(
            update={
                "promotions_applied": results,
                "messages": [
                    ToolMessage(
                        content=message,
                        tool_call_id=tool_call_id,
                        artifact=results,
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
