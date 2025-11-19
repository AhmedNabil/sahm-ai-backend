"""Search products tool for products agent."""

from typing import Annotated
from langchain_core.tools import InjectedToolCallId, tool
from langchain_core.messages import ToolMessage
from langgraph.types import Command


@tool(parse_docstring=True)
async def search_products(
    query: str,
    category: str = "",
    tool_call_id: Annotated[str, InjectedToolCallId] = "",
) -> Command:
    """Search for products by name or category.

    Args:
        query: Search query (product name or description)
        category: Optional category filter (ألبان، عصاير، جبن، زبادي)
        tool_call_id: The ID of the tool call (injected automatically)

    Returns:
        Command object with state updates including search results
    """
    try:
        # TODO: Replace with actual search API/database
        # Mock product search
        all_products = [
            {
                "product_id": "PROD001",
                "name": "لبن جهينة كامل الدسم",
                "category": "ألبان",
                "unit": "لتر",
                "price": 25.0,
                "in_stock": True,
                "stock_quantity": 500,
            },
            {
                "product_id": "PROD002",
                "name": "لبن جهينة قليل الدسم",
                "category": "ألبان",
                "unit": "لتر",
                "price": 27.0,
                "in_stock": True,
                "stock_quantity": 350,
            },
            {
                "product_id": "PROD003",
                "name": "عصير بيتي برتقال",
                "category": "عصاير",
                "unit": "لتر",
                "price": 35.0,
                "in_stock": True,
                "stock_quantity": 200,
            },
            {
                "product_id": "PROD004",
                "name": "عصير بيتي مانجو",
                "category": "عصائر",
                "unit": "لتر",
                "price": 38.0,
                "in_stock": True,
                "stock_quantity": 180,
            },
            {
                "product_id": "PROD005",
                "name": "جبنة بيضا",
                "category": "جبن",
                "unit": "كيلو",
                "price": 45.0,
                "in_stock": True,
                "stock_quantity": 120,
            },
            {
                "product_id": "PROD006",
                "name": "زبادي فاكهة",
                "category": "زبادي",
                "unit": "علبة",
                "price": 15.0,
                "in_stock": True,
                "stock_quantity": 400,
            },
        ]

        # Filter by search query
        query_lower = query.lower()
        results = [
            p
            for p in all_products
            if query_lower in p["name"].lower() or query_lower in p["category"].lower()
        ]

        # Filter by category if provided
        if category:
            results = [p for p in results if p["category"] == category]

        total_results = len(results)
        in_stock = sum(1 for p in results if p["in_stock"])

        message = f"لقينا {total_results} منتج - متوفر منهم {in_stock}"
        if category:
            message += f" - الفئة: {category}"

        return Command(
            update={
                "product_search_results": results,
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
                        content=f"حدث خطأ في البحث: {str(e)}",
                        tool_call_id=tool_call_id,
                    )
                ]
            }
        )
