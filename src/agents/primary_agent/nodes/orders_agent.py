"""Orders Agent - Handles cart management and order creation."""

from datetime import UTC, datetime

from langchain.agents import create_agent

from src.agents.primary_agent.context import PrimaryContext
from src.agents.primary_agent.prompts.prompt_renderer import render_prompt
from src.agents.primary_agent import tools
from src.agents.primary_agent.middleware import backend_agent_stopper
from src.agents.primary_agent.nodes.streaming_tool_executor import (
    StreamingToolMiddleware,
)


def orders_agent(model_str: str = "gpt-4o", context: PrimaryContext | None = None):
    """Create orders agent graph with state awareness.

    Factory function that returns a compiled agent graph for order management.
    Now accepts state context to render dynamic prompts with cart info.

    Args:
        model_str: Model string (e.g., "gpt-4o")
        context: PrimaryContext with cart info from state

    Returns:
        Compiled agent graph that can be used in supervisor
    """
    # Get context with defaults
    if context is None:
        context = PrimaryContext()

    # Parse model string: "openai/gpt-4o" -> "gpt-4o"
    if "/" in model_str:
        model_str = model_str.split("/", 1)[1]

    # Load orders agent prompt from YAML with customer context
    system_prompt = render_prompt(
        "orders_agent",
        context={
            "system_time": datetime.now(tz=UTC).isoformat(),
            "customer_info": {
                "phone_number": context.phone_number,
                "customer_name": context.customer_name,
                "customer_segment": context.customer_segment,
            },
            "customer_segment": context.customer_segment,
            "cart_items": [],
            "cart_total": 0,
            "conversation_history": [],
        },
    )

    # Create a ReAct agent for orders
    orders_tools = [
        tools.add_to_cart,
        tools.remove_from_cart,
        tools.update_cart_quantity,
        tools.create_order,
        tools.track_order,
        tools.get_order_details,
        tools.set_next_action,
    ]

    # Create and return the compiled agent graph with middleware
    return create_agent(
        model=model_str,
        tools=orders_tools,
        system_prompt=system_prompt,
        middleware=[backend_agent_stopper],  # Stop after tool execution
        name="orders_agent",
    )
