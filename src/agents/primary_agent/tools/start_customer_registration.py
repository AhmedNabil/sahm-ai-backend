"""Start customer registration tool for classifier agent."""

from typing import Annotated, Any
from datetime import datetime
from langchain_core.tools import InjectedToolCallId, tool
from langchain_core.messages import ToolMessage
from langgraph.types import Command


@tool(parse_docstring=True)
async def start_customer_registration(
    phone_number: str,
    business_name: str = "",
    tool_call_id: Annotated[str, InjectedToolCallId] = "",
) -> Command:
    """Start registration process for new customer.

    Args:
        phone_number: Customer phone number (e.g., "01012345678")
        business_name: Optional business name
        tool_call_id: The ID of the tool call (injected automatically)

    Returns:
        Command object with state updates including new customer data
    """
    try:

        # TODO: Replace with actual database insert
        # Mock customer registration
        new_customer = {
            "customer_id": phone_number,
            "phone_number": phone_number,
            "business_name": business_name or "غير محدد",
            "registration_date": datetime.utcnow().isoformat(),
            "segment": "new",
            "tier_level": 0,
            "status": "pending_verification",
            "verification_code": "1234",  # In real system, send via SMS
            "welcome_discount": 0.10,  # 10% for first order
            "onboarding_complete": False,
            "preferences": {
                "language": "ar-EG",
                "notification_channel": "sms",
            },
        }

        message = f"تم بدء التسجيل للعميل الجديد - الرقم: {phone_number}"
        if business_name:
            message += f" - النشاط: {business_name}"
        message += " - خصم 10% على أول طلب"

        return Command(
            update={
                "customer_id": phone_number,
                "customer_type": "new",
                "customer_segment": "new",
                "phone_number": phone_number,
                "messages": [
                    ToolMessage(
                        content=message,
                        tool_call_id=tool_call_id,
                        artifact=new_customer,
                    )
                ],
            }
        )

    except Exception as e:
        return Command(
            update={
                "messages": [
                    ToolMessage(
                        content=f"حدث خطأ في بدء التسجيل: {str(e)}",
                        tool_call_id=tool_call_id,
                    )
                ]
            }
        )
