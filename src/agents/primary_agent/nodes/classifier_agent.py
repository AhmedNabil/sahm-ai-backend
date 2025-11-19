"""Classifier Agent - Customer identification with parallel DB calls."""

from datetime import UTC, datetime

from langchain.agents import create_agent

from src.agents.primary_agent.context import PrimaryContext
from src.agents.primary_agent.prompts.prompt_renderer import render_prompt
from src.agents.primary_agent import tools
from src.agents.primary_agent.middleware import backend_agent_stopper
from src.agents.primary_agent.nodes.streaming_tool_executor import (
    StreamingToolMiddleware,
)


def classifier_agent(model_str: str = "gpt-4o", context: PrimaryContext | None = None):
    """Create classifier agent graph.

    Factory function that returns a compiled agent graph for customer classification.
    Customer info will be available through state during execution.

    Args:
        model_str: Model string (e.g., "gpt-4o")
        context: PrimaryContext for configuration only (NOT customer data)

    Returns:
        Compiled agent graph that can be used in supervisor
    """
    # Get context with defaults
    if context is None:
        context = PrimaryContext()

    # Parse model string: "openai/gpt-4o" -> "gpt-4o"
    if "/" in model_str:
        model_str = model_str.split("/", 1)[1]

    # Load classifier agent prompt from YAML with customer context
    system_prompt = render_prompt(
        "classifier_agent",
        context={
            "system_time": datetime.now(tz=UTC).isoformat(),
            # Flat variables for direct template access
            "phone_number": context.phone_number or "",
            "customer_id": context.customer_id or "",
            "customer_name": context.customer_name or "",
            "customer_type": context.customer_type,
            "customer_segment": context.customer_segment,
            "total_orders": context.total_orders,
            "last_order_total": context.last_order_total,
            "last_order_date": context.last_order_date,
        },
    )

    # Create a ReAct agent for classification with optimized tools
    classifier_tools = [
        tools.identify_customer,  # Parallel DB calls inside
        tools.get_customer_segment,
        tools.get_recent_orders,
        tools.start_customer_registration,
        tools.set_next_action,
    ]

    # Create and return the compiled agent graph with middleware
    return create_agent(
        model=model_str,
        tools=classifier_tools,
        system_prompt=system_prompt,
        middleware=[backend_agent_stopper],  # Stop after tool execution
        name="classifier_agent",
    )
