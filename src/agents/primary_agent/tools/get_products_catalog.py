"""
This module contains the products catalog tool.
"""

import asyncio
from typing import Annotated
from langchain_core.tools import InjectedToolCallId, tool
from langchain_core.messages import ToolMessage
from langgraph.types import Command


@tool(parse_docstring=True)
async def get_products_catalog(
    tool_call_id: Annotated[str, InjectedToolCallId],
) -> Command:
    """Get the products catalog from database or API.

    This tool fetches the complete product catalog including milk, cheese, yogurt,
    and juices with their current prices and availability.

    Args:
        tool_call_id: The ID of the tool call (injected automatically)

    Returns:
        Command object with state updates including products list and tool message
    """
    try:
        # Simulate parallel API calls
        async with asyncio.TaskGroup() as group:
            catalog_task = group.create_task(
                asyncio.sleep(0.08, result="لبن، جبنة، زبادي")
            )
            inventory_task = group.create_task(asyncio.sleep(0.12, result="متوفر"))
            prices_task = group.create_task(asyncio.sleep(0.10, result="أسعار تنافسية"))

        # Tasks are already completed after exiting TaskGroup context
        catalog_result = catalog_task.result()
        inventory_result = inventory_task.result()
        prices_result = prices_task.result()

        products = [
            {
                "product_id": 1,
                "name": "لبن جهينة كامل الدسم",
                "price": 25.0,
                "category": "ألبان",
                "unit": "لتر",
                "description": "لبن طازج كامل الدسم",
            },
            {
                "product_id": 2,
                "name": "جبنة بيضا قريش",
                "price": 35.0,
                "category": "أجبان",
                "unit": "كيلو",
                "description": "جبنة قريش طازة",
            },
            {
                "product_id": 3,
                "name": "زبادي نادك",
                "price": 12.0,
                "category": "زبادي",
                "unit": "علبة",
                "description": "زبادي بلدي",
            },
        ]

        # ✅ Return Command to update state with products AND add tool message
        return Command(
            update={
                "available_products": products,
                "messages": [
                    ToolMessage(
                        content=f"عندنا {len(products)} منتج متاح: {catalog_result}",
                        tool_call_id=tool_call_id,
                        artifact=products,
                    )
                ],
            }
        )
    except Exception as e:
        return Command(
            update={
                "messages": [
                    ToolMessage(
                        content="للأسف مش قادر أجيب المنتجات دلوقتي.",
                        tool_call_id=tool_call_id,
                    )
                ]
            }
        )
