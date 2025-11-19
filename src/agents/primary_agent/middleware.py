"""Middleware for backend agents to stop after first tool execution.

This middleware ensures backend agents (classifier, products, orders, promotions)
execute tools once and then stop, without generating text responses.
"""

from typing import Any
from langchain.agents.middleware import after_model
from langchain.agents import AgentState
from langchain_core.messages import AIMessage
from langgraph.runtime import Runtime


@after_model
def backend_agent_stopper(state: AgentState, runtime: Runtime) -> dict[str, Any] | None:
    """Force backend agents to stop after any tool execution.

    Backend agents should:
    1. Call tools to update state
    2. Stop immediately (no text response loop)

    This middleware checks if tools were just executed and forces the agent to END.
    """
    messages = state.get("messages", [])

    if not messages:
        return None

    # Count tool messages in the conversation
    tool_message_count = sum(
        1 for msg in messages if hasattr(msg, "type") and msg.type == "tool"
    )

    # If we have tool messages, force END by jumping to end
    if tool_message_count > 0:
        # Check if last message is AI message without tool calls
        last_message = messages[-1]

        if hasattr(last_message, "type") and last_message.type == "ai":
            # If AI message has no tool_calls, it's trying to generate text
            if not getattr(last_message, "tool_calls", None):
                # Force jump to END - just remove the text generation message
                # Don't add empty message, just jump to end
                return {"jump_to": "end"}

    return None
