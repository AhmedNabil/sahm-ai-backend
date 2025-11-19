"""
Al-Mara'i Sales Agent - Proactive Integration
LangGraph-based sales agent with hybrid adaptive mode
"""

import logging
from langgraph.graph import StateGraph, START, END

from src.agents.dairy_agent.context import Context
from src.agents.dairy_agent.state import InputState, AgentState
from src.agents.dairy_agent.nodes import (
    sales_agent_node,
    proactive_optimizer_node,
    execute_tools,
)

logger = logging.getLogger(__name__)


def build_sales_graph():
    """Build the sales agent graph with proactive features"""

    graph = StateGraph(AgentState, input_schema=InputState, context_schema=Context)

    # Add nodes
    graph.add_node("sales_agent", sales_agent_node)
    graph.add_node("proactive_optimizer", proactive_optimizer_node)
    graph.add_node("tool_executor", execute_tools)

    # Add edges
    graph.add_edge(START, "sales_agent")

    # Conditional edge: if tools needed, go to tool executor
    def should_execute_tools(state):
        return "tools" if state.pending_tool_calls else "continue"

    graph.add_conditional_edges(
        "sales_agent",
        should_execute_tools,
        {"tools": "tool_executor", "continue": "proactive_optimizer"},
    )

    graph.add_edge("tool_executor", "sales_agent")
    graph.add_edge("proactive_optimizer", END)

    return graph.compile()


# Create default graph instance
graph = build_sales_graph()

__all__ = ["graph", "build_sales_graph"]
