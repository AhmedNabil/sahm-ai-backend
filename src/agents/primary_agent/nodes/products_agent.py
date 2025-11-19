"""Products Agent - Handles product catalog and recommendations."""

from datetime import UTC, datetime

from langchain.agents import create_agent

from src.agents.primary_agent.context import PrimaryContext
from src.agents.primary_agent.prompts.prompt_renderer import render_prompt
from src.agents.primary_agent import tools
from src.agents.primary_agent.middleware import backend_agent_stopper
from src.agents.primary_agent.nodes.streaming_tool_executor import (
    StreamingToolMiddleware,
)


def products_agent(model_str: str = "gpt-4o", context: PrimaryContext | None = None):
    """Create products agent graph with state awareness.

    Factory function that returns a compiled agent graph for products management.
    Now accepts state context to render dynamic prompts with customer info.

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

    # Load products agent prompt from YAML with customer context
    system_prompt = render_prompt(
        "products_agent",
        context={
            "system_time": datetime.now(tz=UTC).isoformat(),
            "customer_info": {
                "phone_number": context.phone_number,
                "customer_name": context.customer_name,
                "customer_segment": context.customer_segment,
                "total_orders": context.total_orders,
                "last_order_total": context.last_order_total,
            },
            "customer_segment": context.customer_segment,
            "customer_discount": 10 if context.customer_segment == "VIP" else 5,
            "available_products": [],
            "conversation_history": [],
        },
    )

    # Create a ReAct agent for products with parallel-optimized tools
    products_tools = [
        tools.get_products_catalog,  # Parallel API calls inside
        tools.search_products,
        tools.check_inventory,
        tools.get_product_pricing,
        tools.get_alternatives,
        tools.set_next_action,
    ]

    # Create and return the compiled agent graph with middleware
    return create_agent(
        model=model_str,
        tools=products_tools,
        system_prompt=system_prompt,
        middleware=[backend_agent_stopper],  # Stop after tool execution
        name="products_agent",
    )
