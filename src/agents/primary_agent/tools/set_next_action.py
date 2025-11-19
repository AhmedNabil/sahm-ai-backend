"""Set next action tool - used by agents to control routing."""

from typing import Annotated
from langchain_core.tools import InjectedToolCallId, tool
from langchain_core.messages import ToolMessage
from langgraph.types import Command


@tool(parse_docstring=True)
async def set_next_action(
    action: str,
    tool_call_id: Annotated[str, InjectedToolCallId],
) -> Command:
    """Set the next action/agent to route to.

    This tool allows agents to control the conversation flow by specifying
    which agent should handle the next step.

    Args:
        action: Name of the next agent to route to (classifier, products, orders, promotions, conversation, or end)
        tool_call_id: The ID of the tool call (injected automatically)

    Returns:
        Command object with state updates for routing
    """
    try:

        valid_actions = [
            "classifier",
            "products",
            "orders",
            "promotions",
            "conversation",
            "end",
        ]

        if action not in valid_actions:
            message = f"❌ Action '{action}' غير صحيح. الخيارات المتاحة: {', '.join(valid_actions)}"
            return Command(
                update={
                    "messages": [
                        ToolMessage(
                            content=message,
                            tool_call_id=tool_call_id,
                            artifact={"valid": False, "action": action},
                        )
                    ]
                }
            )

        # Friendly messages for routing
        messages = {
            "classifier": "جاري تحديد هوية العميل...",
            "products": "جاري عرض المنتجات المتاحة...",
            "orders": "جاري معالجة الطلب...",
            "promotions": "جاري عرض العروض والخصومات...",
            "conversation": "جاري الرد على الاستفسار...",
            "end": "تم إنهاء المحادثة بنجاح.",
        }

        message = messages.get(action, f"جاري التوجيه إلى {action}")

        return Command(
            update={
                "next_action": action,
                "messages": [
                    ToolMessage(
                        content=message,
                        tool_call_id=tool_call_id,
                        artifact={
                            "valid": True,
                            "next_action": action,
                            "from_agent": "unknown",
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
                        content=f"حدث خطأ في تحديد الإجراء التالي: {str(e)}",
                        tool_call_id=tool_call_id,
                    )
                ]
            }
        )
