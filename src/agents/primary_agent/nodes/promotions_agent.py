"""Promotions Agent - Handles discounts, offers and promo codes."""

from datetime import UTC, datetime

from langchain.agents import create_agent

from src.agents.primary_agent.context import PrimaryContext
from src.agents.primary_agent.prompts.prompt_renderer import render_prompt
from src.agents.primary_agent import tools
from src.agents.primary_agent.middleware import backend_agent_stopper


def promotions_agent(model_str: str = "gpt-4o", context: PrimaryContext | None = None):
    """Create promotions agent graph with state awareness.

    Factory function that returns a compiled agent graph for promotions management.
    Now accepts state context to render dynamic prompts with cart and customer info.

    Args:
        model_str: Model string (e.g., "gpt-4o")
        context: PrimaryContext with cart and customer info from state

    Returns:
        Compiled agent graph that can be used in supervisor
    """
    # Get context with defaults
    if context is None:
        context = PrimaryContext()

    # Parse model string: "openai/gpt-4o" -> "gpt-4o"
    if "/" in model_str:
        model_str = model_str.split("/", 1)[1]

    # Load promotions agent prompt from YAML with customer context
    segment_discount = {
        "VIP": 10,
        "premium": 7,
        "regular": 5,
        "new": 10,
    }.get(context.customer_segment, 5)

    system_prompt = render_prompt(
        "promotions_agent",
        context={
            "system_time": datetime.now(tz=UTC).isoformat(),
            "customer_info": {
                "phone_number": context.phone_number,
                "customer_name": context.customer_name,
                "customer_segment": context.customer_segment,
                "total_orders": context.total_orders,
            },
            "customer_segment": context.customer_segment,
            "segment_discount": segment_discount,
            "cart_items": [],
            "promotions_applied": [],
            "conversation_history": [],
        },
    )

    # Create a ReAct agent for promotions
    promotions_tools = [
        tools.get_active_promo,
        tools.check_promotions,
        tools.apply_promo_code,
        tools.calculate_discount,
        tools.calculate_total_savings,
        tools.set_next_action,
    ]

    # Create and return the compiled agent graph with middleware
    return create_agent(
        model=model_str,
        tools=promotions_tools,
        system_prompt=system_prompt,
        middleware=[backend_agent_stopper],  # Stop after tool execution
        name="promotions_agent",
    )
