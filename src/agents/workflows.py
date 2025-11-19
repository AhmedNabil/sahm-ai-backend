"""LangGraph workflows for agent orchestration.

This module provides LangGraph StateGraph workflows for orchestrating
multi-step agent tasks with durable execution and state management.
"""

from typing import Any, Literal, TypedDict

from langchain_core.messages import AIMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph

from src.core.config import settings
from src.core.logging import get_logger

logger = get_logger(__name__)


class AgentState(TypedDict):
    """State for agent workflow."""

    messages: list
    agent_id: str
    task_id: str | None
    context: dict[str, Any]
    next_step: str | None
    error: str | None


class TaskExecutionState(TypedDict):
    """State for task execution workflow."""

    messages: list
    task_id: str
    task_type: str
    status: Literal["pending", "running", "completed", "failed"]
    result: dict[str, Any] | None
    error: str | None


async def process_message(state: AgentState) -> AgentState:
    """Process a message through the LLM.

    Args:
        state: Current agent state

    Returns:
        Updated state with LLM response
    """
    logger.info(
        "processing_message",
        agent_id=state["agent_id"],
        messages_count=len(state["messages"]),
    )

    try:
        # Initialize LLM (using OpenAI by default)
        llm = ChatOpenAI(
            model=settings.openai_model_name,
            temperature=0.7,
            api_key=(
                settings.openai_api_key.get_secret_value()
                if settings.openai_api_key
                else None
            ),
        )

        # Get response from LLM
        response = await llm.ainvoke(state["messages"])

        # Add response to messages
        state["messages"].append(response)

        logger.info(
            "message_processed",
            agent_id=state["agent_id"],
            response_length=len(response.content),
        )

        return state

    except Exception as e:
        logger.error(
            "message_processing_failed",
            agent_id=state["agent_id"],
            error=str(e),
        )
        state["error"] = str(e)
        return state


async def check_completion(state: AgentState) -> Literal["continue", "end"]:
    """Check if the conversation should continue or end.

    Args:
        state: Current agent state

    Returns:
        "continue" or "end"
    """
    # If there's an error, end the conversation
    if state.get("error"):
        return "end"

    # Check if the last message indicates completion
    if state["messages"]:
        last_message = state["messages"][-1]
        if isinstance(last_message, AIMessage):
            content = last_message.content.lower()
            if any(word in content for word in ["goodbye", "bye", "done", "complete"]):
                return "end"

    return "continue"


def create_agent_workflow() -> StateGraph:
    """Create a LangGraph workflow for agent conversations.

    Returns:
        Compiled StateGraph workflow
    """
    logger.info("creating_agent_workflow")

    # Create the graph
    workflow = StateGraph(AgentState)

    # Add nodes
    workflow.add_node("process_message", process_message)

    # Add edges
    workflow.add_edge(START, "process_message")
    workflow.add_conditional_edges(
        "process_message",
        check_completion,
        {
            "continue": "process_message",
            "end": END,
        },
    )

    # Compile the graph
    compiled_workflow = workflow.compile()

    logger.info("agent_workflow_created")

    return compiled_workflow


async def execute_task_step(state: TaskExecutionState) -> TaskExecutionState:
    """Execute a single step of a task.

    Args:
        state: Current task state

    Returns:
        Updated task state
    """
    logger.info(
        "executing_task_step",
        task_id=state["task_id"],
        task_type=state["task_type"],
        status=state["status"],
    )

    try:
        state["status"] = "running"

        # Initialize LLM
        llm = ChatOpenAI(
            model=settings.openai_model_name,
            temperature=0.7,
            api_key=(
                settings.openai_api_key.get_secret_value()
                if settings.openai_api_key
                else None
            ),
        )

        # Process messages
        if not state["messages"]:
            # Add system message for task type
            state["messages"].append(
                SystemMessage(content=f"You are executing a {state['task_type']} task.")
            )

        # Get LLM response
        response = await llm.ainvoke(state["messages"])
        state["messages"].append(response)

        # Update result
        state["result"] = {
            "output": response.content,
            "completed": True,
        }

        state["status"] = "completed"

        logger.info(
            "task_step_executed",
            task_id=state["task_id"],
            status=state["status"],
        )

        return state

    except Exception as e:
        logger.error(
            "task_step_failed",
            task_id=state["task_id"],
            error=str(e),
        )
        state["status"] = "failed"
        state["error"] = str(e)
        return state


async def check_task_completion(
    state: TaskExecutionState,
) -> Literal["continue", "complete", "failed"]:
    """Check if task execution should continue.

    Args:
        state: Current task state

    Returns:
        "continue", "complete", or "failed"
    """
    if state["status"] == "failed":
        return "failed"

    if state["status"] == "completed":
        return "complete"

    return "continue"


def create_task_workflow() -> StateGraph:
    """Create a LangGraph workflow for task execution.

    Returns:
        Compiled StateGraph workflow
    """
    logger.info("creating_task_workflow")

    # Create the graph
    workflow = StateGraph(TaskExecutionState)

    # Add nodes
    workflow.add_node("execute_step", execute_task_step)

    # Add edges
    workflow.add_edge(START, "execute_step")
    workflow.add_conditional_edges(
        "execute_step",
        check_task_completion,
        {
            "continue": "execute_step",
            "complete": END,
            "failed": END,
        },
    )

    # Compile the graph
    compiled_workflow = workflow.compile()

    logger.info("task_workflow_created")

    return compiled_workflow


# Create global workflow instances
agent_workflow = create_agent_workflow()
task_workflow = create_task_workflow()
