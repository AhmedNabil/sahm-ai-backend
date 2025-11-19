"""Conversation Agent - Handles general chat and greetings."""

from datetime import UTC, datetime

from langchain.agents import create_agent

from src.agents.primary_agent.context import PrimaryContext
from src.agents.primary_agent.prompts.prompt_renderer import render_prompt
from src.agents.primary_agent import tools


def conversation_agent(
    model_str: str = "gpt-4o", context: PrimaryContext | None = None
):
    """Create conversation agent graph with state awareness.

    Factory function that returns a compiled agent graph for general conversation.
    Now accepts state context to personalize responses.

    Args:
        model_str: Model string (e.g., "gpt-4o")
        context: PrimaryContext with customer info from state

    Returns:
        Compiled agent graph that can be used in supervisor
    """
    # Get context with defaults
    if context is None:
        context = PrimaryContext()

    # Parse model string: "openai/gpt-4o" -> "gpt-4o"
    if "/" in model_str:
        model_str = model_str.split("/", 1)[1]

    # Load conversation agent prompt from YAML with customer context
    system_prompt = render_prompt(
        "conversation_agent",
        context={
            "system_time": datetime.now(tz=UTC).isoformat(),
            # Pass customer info as flat variables for YAML template
            "customer_name": context.customer_name or "الأستاذ",
            "customer_type": context.customer_type,
            "last_order_summary": (
                f"{context.last_order_total} جنيه"
                if context.last_order_total
                else "لا يوجد"
            ),
            "total_orders": context.total_orders,
            "customer_segment": context.customer_segment,
            "available_agents": [
                "classifier",
                "products",
                "orders",
                "promotions",
            ],
            "conversation_history": [],
        },
    )

    # Create a ReAct agent for conversation (minimal tools - fast routing)
    conversation_tools = [tools.set_next_action]

    # Create and return the compiled agent graph
    # Note: No middleware - conversation agent generates customer-facing responses
    return create_agent(
        model=model_str,
        tools=conversation_tools,
        system_prompt=system_prompt,
        name="conversation_agent",
    )
