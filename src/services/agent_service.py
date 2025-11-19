"""LangChain agent service for tool-calling and agentic workflows.

This module provides LangChain agents with tools for executing
various tasks like web search, calculations, and more.
"""

import time
from collections.abc import Callable
from typing import Any

from langchain.agents import create_agent
from langchain_core.tools import tool

from src.core.config import settings
from src.core.logging import get_logger
from src.core.metrics import (
    llm_calls_total,
    llm_inference_duration_seconds,
    llm_stream_duration_seconds,
)

logger = get_logger(__name__)


# Define tools for the agent
@tool
def get_weather(city: str) -> str:
    """Get current weather for a given city.

    Args:
        city: Name of the city

    Returns:
        Weather information
    """
    logger.info("getting_weather", city=city)
    # Mock weather data
    return f"The weather in {city} is sunny with a temperature of 72°F (22°C)."


@tool
def calculate(expression: str) -> str:
    """Calculate a mathematical expression.

    Args:
        expression: Mathematical expression to evaluate

    Returns:
        Calculation result
    """
    import ast
    import operator

    logger.info("calculating", expression=expression)

    # Allowed operations for safe evaluation
    allowed_operators = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.Mod: operator.mod,
        ast.Pow: operator.pow,
        ast.USub: operator.neg,
    }

    def eval_expr(node):
        """Safely evaluate math expression AST node."""
        if isinstance(node, ast.Num):  # number
            return node.n
        elif isinstance(node, ast.BinOp):  # binary operation
            op_type = type(node.op)
            if op_type not in allowed_operators:
                raise ValueError(f"Unsupported operator: {op_type.__name__}")
            return allowed_operators[op_type](
                eval_expr(node.left), eval_expr(node.right)
            )
        elif isinstance(node, ast.UnaryOp):  # unary operation
            op_type = type(node.op)
            if op_type not in allowed_operators:
                raise ValueError(f"Unsupported operator: {op_type.__name__}")
            return allowed_operators[op_type](eval_expr(node.operand))
        else:
            raise ValueError(f"Unsupported expression type: {type(node).__name__}")

    try:
        # Parse and evaluate the expression
        tree = ast.parse(expression, mode="eval")
        result = eval_expr(tree.body)
        return f"The result of {expression} is {result}"
    except (ValueError, SyntaxError, ZeroDivisionError) as e:
        logger.warning(
            "rejected_unsafe_expression", expression=expression, error=str(e)
        )
        return f"Error: {str(e)}"


@tool
def search_web(query: str) -> str:
    """Search the web for information.

    Args:
        query: Search query

    Returns:
        Search results
    """
    logger.info("searching_web", query=query)
    # Mock search results
    return f"Here are some results for '{query}': [Mock result 1, Mock result 2, Mock result 3]"


@tool
def get_current_time() -> str:
    """Get the current time.

    Returns:
        Current time string
    """
    logger.info("getting_current_time")
    import datetime

    return (
        f"The current time is {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    )


class AgentService:
    """Service for managing LangChain agents."""

    def __init__(self):
        """Initialize the agent service."""
        self.model = settings.openai_model_name
        self.api_key = (
            settings.openai_api_key.get_secret_value()
            if settings.openai_api_key
            else None
        )
        self.tools = [get_weather, calculate, search_web, get_current_time]

        logger.info(
            "agent_service_initialized",
            model=self.model,
            tools_count=len(self.tools),
        )

    def create_agent_executor(
        self,
        system_prompt: str | None = None,
        tools: list[Callable] | None = None,
    ):
        """Create a LangChain agent executor.

        Args:
            system_prompt: Optional system prompt for the agent
            tools: Optional list of tools (defaults to service tools)

        Returns:
            Agent executor
        """
        logger.info("creating_agent_executor")

        try:
            # Use default tools if none provided
            agent_tools = tools or self.tools

            # Default system prompt
            if not system_prompt:
                system_prompt = """You are a helpful AI assistant with access to various tools.
Use the tools when needed to answer questions accurately.
Always explain your reasoning and be concise."""

            # Create ChatOpenAI instance with API key
            from langchain_openai import ChatOpenAI

            llm = ChatOpenAI(
                model=self.model,
                api_key=self.api_key,
                temperature=0.7,
            )

            # Create the agent using LangChain v1.0 API
            agent: Any = create_agent(
                model=llm,
                tools=agent_tools,
                system_prompt=system_prompt,
            )

            logger.info(
                "agent_executor_created",
                tools_count=len(agent_tools),
            )

            return agent

        except Exception as e:
            logger.error(
                "agent_executor_creation_failed",
                error=str(e),
            )
            raise

    async def run_agent(
        self,
        agent,
        user_message: str,
        agent_id: str | None = None,
    ) -> dict[str, Any]:
        """Run an agent with a user message.

        Args:
            agent: Agent executor
            user_message: User's message
            agent_id: Optional agent ID for logging

        Returns:
            Agent response
        """
        logger.info(
            "running_agent",
            agent_id=agent_id,
            message_length=len(user_message),
        )

        start_time = time.time()

        try:
            # Invoke the agent
            response = agent.invoke(
                {"messages": [{"role": "user", "content": user_message}]}
            )

            duration = time.time() - start_time

            # Record metrics
            llm_calls_total.labels(model=self.model).inc()
            llm_inference_duration_seconds.labels(model=self.model).observe(duration)

            logger.info(
                "agent_run_completed",
                agent_id=agent_id,
                duration=duration,
            )

            return {
                "response": (
                    response.get("messages", [])[-1].content
                    if response.get("messages")
                    else "No response"
                ),
                "duration": duration,
                "success": True,
            }

        except Exception as e:
            duration = time.time() - start_time

            logger.error(
                "agent_run_failed",
                agent_id=agent_id,
                error=str(e),
                duration=duration,
            )

            return {
                "response": f"Error: {str(e)}",
                "duration": duration,
                "success": False,
                "error": str(e),
            }

    async def stream_agent(
        self,
        agent,
        user_message: str,
        agent_id: str | None = None,
    ):
        """Stream agent responses.

        Args:
            agent: Agent executor
            user_message: User's message
            agent_id: Optional agent ID for logging

        Yields:
            Response chunks
        """
        logger.info(
            "streaming_agent",
            agent_id=agent_id,
            message_length=len(user_message),
        )

        start_time = time.time()

        try:
            # Stream the agent response
            async for chunk in agent.astream(
                {"messages": [{"role": "user", "content": user_message}]}
            ):
                yield chunk

            duration = time.time() - start_time

            # Record metrics
            llm_stream_duration_seconds.labels(model=self.model).observe(duration)

            logger.info(
                "agent_stream_completed",
                agent_id=agent_id,
                duration=duration,
            )

        except Exception as e:
            duration = time.time() - start_time

            logger.error(
                "agent_stream_failed",
                agent_id=agent_id,
                error=str(e),
                duration=duration,
            )

            yield {"error": str(e)}


# Global agent service instance
agent_service = AgentService()
