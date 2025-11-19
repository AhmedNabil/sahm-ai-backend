"""Apply promo code tool for promotions agent."""

from typing import Annotated, Any
from datetime import datetime
from langchain_core.tools import InjectedToolCallId, tool
from langchain_core.messages import ToolMessage
from langgraph.types import Command


@tool(parse_docstring=True)
async def apply_promo_code(
    promo_code: str,
    cart_items: list[dict[str, Any]],
    tool_call_id: Annotated[str, InjectedToolCallId],
) -> Command:
    """Apply a promo code to the cart and calculate discount.

    Args:
        promo_code: Promotional code to apply (e.g., "SUMMER2024")
        cart_items: List of items in cart, each item should contain product, category, quantity, and unit_price keys
        tool_call_id: The ID of the tool call (injected automatically)

    Returns:
        Command object with state updates including discount details
    """
    try:

        # TODO: Fetch from database
        # Mock promo codes
        valid_codes = {
            "SUMMER2024": {
                "code": "SUMMER2024",
                "description": "خصم صيفي على العصاير",
                "discount_percent": 10,
                "category": "عصاير",
                "valid_until": "2024-12-31",
                "min_amount": 500,
            },
            "MILK20": {
                "code": "MILK20",
                "description": "خصم على الألبان",
                "discount_percent": 20,
                "category": "ألبان",
                "valid_until": "2024-12-31",
                "min_amount": 1000,
            },
        }

        # Check if code exists
        if promo_code.upper() not in valid_codes:
            message = f"❌ الكود '{promo_code}' غير صحيح أو منتهي الصلاحية."
            return Command(
                update={
                    "messages": [
                        ToolMessage(
                            content=message,
                            tool_call_id=tool_call_id,
                            artifact={"valid": False, "code": promo_code},
                        )
                    ]
                }
            )

        promo = valid_codes[promo_code.upper()]

        # Calculate cart total for applicable items
        applicable_items = [
            item for item in cart_items if item.get("category") == promo["category"]
        ]

        if not applicable_items:
            message = f"❌ الكود '{promo_code}' ينطبق فقط على {promo['category']}."
            return Command(
                update={
                    "messages": [
                        ToolMessage(
                            content=message,
                            tool_call_id=tool_call_id,
                            artifact={"valid": False, "reason": "no_applicable_items"},
                        )
                    ]
                }
            )

        applicable_total = sum(
            item.get("unit_price", 0) * item.get("quantity", 0)
            for item in applicable_items
        )

        # Check minimum amount
        if applicable_total < promo["min_amount"]:
            message = f"❌ الحد الأدنى للاستفادة من الكود {promo['min_amount']} جنيه. إجمالي {promo['category']} في السلة: {applicable_total} جنيه"
            return Command(
                update={
                    "messages": [
                        ToolMessage(
                            content=message,
                            tool_call_id=tool_call_id,
                            artifact={
                                "valid": False,
                                "reason": "below_minimum",
                                "required": promo["min_amount"],
                                "current": applicable_total,
                            },
                        )
                    ]
                }
            )

        # Calculate discount
        discount_amount = applicable_total * (promo["discount_percent"] / 100)
        new_total = applicable_total - discount_amount

        discount_details = {
            "valid": True,
            "code": promo_code.upper(),
            "description": promo["description"],
            "discount_percent": promo["discount_percent"],
            "applicable_category": promo["category"],
            "original_total": applicable_total,
            "discount_amount": discount_amount,
            "new_total": new_total,
            "savings": discount_amount,
            "applied_at": datetime.now().isoformat(),
        }

        message = f"""✅ تم تطبيق الكود بنجاح!

🎁 **الكود:** {promo_code.upper()}
📝 **الوصف:** {promo['description']}
💰 **خصم {promo['discount_percent']}% على {promo['category']}**

📊 **التفاصيل:**
- الإجمالي قبل الكود: {applicable_total:.2f} جنيه
- الخصم: -{discount_amount:.2f} جنيه
- الإجمالي بعد الكود: {new_total:.2f} جنيه

🎉 **وفرت: {discount_amount:.2f} جنيه!**"""

        return Command(
            update={
                "discount": discount_amount,
                "promotions_applied": [discount_details],
                "messages": [
                    ToolMessage(
                        content=message,
                        tool_call_id=tool_call_id,
                        artifact=discount_details,
                    )
                ],
            }
        )

    except Exception as e:
        return Command(
            update={
                "messages": [
                    ToolMessage(
                        content=f"حدث خطأ في تطبيق الكود: {str(e)}",
                        tool_call_id=tool_call_id,
                    )
                ]
            }
        )
