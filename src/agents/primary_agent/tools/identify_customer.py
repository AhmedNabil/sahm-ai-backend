"""Customer identification tool for the classifier agent."""

import asyncio
from typing import Annotated
from langchain_core.tools import InjectedToolCallId, tool
from langchain_core.messages import ToolMessage
from langgraph.types import Command


@tool(parse_docstring=True)
async def identify_customer(
    phone_number: str,
    tool_call_id: Annotated[str, InjectedToolCallId],
) -> Command:
    """Identify customer and load their data from database.

    This tool performs parallel lookups:
    - Customer profile from cache or database
    - Order history
    - Customer segment (VIP, Premium, Regular)

    Args:
        phone_number: Customer phone number (e.g., "01012345678")
        tool_call_id: The ID of the tool call (injected automatically)

    Returns:
        Command object with state updates including customer data and tool message
    """
    try:
        # TODO: Replace with actual database calls
        # Simulate parallel DB lookups
        async with asyncio.TaskGroup() as group:
            customer_task = group.create_task(
                asyncio.sleep(
                    0.05, result={"name": "أحمد محمود", "business": "سوبر ماركت النصر"}
                )
            )
            history_task = group.create_task(
                asyncio.sleep(
                    0.08,
                    result=[
                        {"order_id": "ORD001", "total": 3200, "date": "2024-11-05"},
                        {"order_id": "ORD002", "total": 2800, "date": "2024-10-28"},
                    ],
                )
            )
            segment_task = group.create_task(asyncio.sleep(0.06, result="VIP"))

        # Tasks are already completed after exiting TaskGroup context
        customer = customer_task.result()
        history = history_task.result()
        segment = segment_task.result()

        if customer:
            message = f"عميل عائد: {customer['name']} من {customer['business']}. الشريحة: {segment}. عدد الطلبات: {len(history)}"

            # Return Command to update state with customer info
            return Command(
                update={
                    "customer_id": phone_number,
                    "customer_name": customer["name"],
                    "customer_type": "returning",
                    "customer_segment": segment,
                    "order_history": history,
                    "last_order": history[0] if history else None,
                    "total_orders": len(history),
                    "messages": [
                        ToolMessage(
                            content=message,
                            tool_call_id=tool_call_id,
                            artifact={
                                "customer_id": phone_number,
                                "name": customer["name"],
                                "business": customer["business"],
                                "segment": segment,
                                "order_history": history,
                                "total_orders": len(history),
                            },
                        )
                    ],
                }
            )
        else:
            message = "عميل جديد - لم يتم العثور على سجل سابق"
            return Command(
                update={
                    "customer_id": phone_number,
                    "customer_type": "new",
                    "customer_segment": "new",
                    "messages": [
                        ToolMessage(
                            content=message,
                            tool_call_id=tool_call_id,
                            artifact={"customer_id": phone_number, "is_new": True},
                        )
                    ],
                }
            )

    except Exception as e:
        return Command(
            update={
                "messages": [
                    ToolMessage(
                        content=f"حدث خطأ في تحديد هوية العميل: {str(e)}",
                        tool_call_id=tool_call_id,
                    )
                ]
            }
        )
