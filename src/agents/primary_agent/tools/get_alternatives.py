"""Get product alternatives tool for products agent."""

from typing import Annotated, Any
from langchain_core.tools import InjectedToolCallId, tool
from langchain_core.messages import ToolMessage
from langgraph.types import Command


@tool(parse_docstring=True)
async def get_alternatives(
    product_id: str,
    reason: str = "out_of_stock",
    tool_call_id: Annotated[str, InjectedToolCallId] = "",
) -> Command:
    """Get alternative products when requested product is unavailable.

    Args:
        product_id: Product ID or name to find alternatives for
        reason: Reason for alternatives (out_of_stock, price, preference)
        tool_call_id: The ID of the tool call (injected automatically)

    Returns:
        Command object with state updates including alternative products
    """
    try:

        # TODO: Replace with actual recommendation engine
        # Mock alternative products based on similarity
        alternatives = [
            {
                "product_id": "PROD002",
                "name": "لبن جهينة قليل الدسم",
                "category": "ألبان",
                "price": 27.0,
                "in_stock": True,
                "stock_quantity": 350,
                "similarity_score": 0.95,
                "reason": "نفس الماركة - أقل دسم",
            },
            {
                "product_id": "PROD007",
                "name": "لبن المراعي كامل الدسم",
                "category": "ألبان",
                "price": 26.0,
                "in_stock": True,
                "stock_quantity": 280,
                "similarity_score": 0.90,
                "reason": "سعر قريب - جودة ممتازة",
            },
            {
                "product_id": "PROD008",
                "name": "لبن دانون كامل الدسم",
                "category": "ألبان",
                "price": 24.0,
                "in_stock": True,
                "stock_quantity": 420,
                "similarity_score": 0.85,
                "reason": "سعر أقل - متوفر بكمية كبيرة",
            },
        ]

        # Sort by similarity score
        alternatives.sort(key=lambda x: x["similarity_score"], reverse=True)

        total_alternatives = len(alternatives)
        avg_price = (
            sum(a["price"] for a in alternatives) / total_alternatives
            if total_alternatives > 0
            else 0
        )

        message = (
            f"لقينا {total_alternatives} بدائل متاحة - متوسط السعر {avg_price:.2f} جنيه"
        )

        return Command(
            update={
                "recommended_products": alternatives,
                "messages": [
                    ToolMessage(
                        content=message,
                        tool_call_id=tool_call_id,
                        artifact=alternatives,
                    )
                ],
            }
        )

    except Exception as e:
        return Command(
            update={
                "messages": [
                    ToolMessage(
                        content=f"حدث خطأ في جلب البدائل: {str(e)}",
                        tool_call_id=tool_call_id,
                    )
                ]
            }
        )
