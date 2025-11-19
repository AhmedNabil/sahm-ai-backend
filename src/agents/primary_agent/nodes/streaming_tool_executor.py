"""Streaming Tool Call Middleware - Non-blocking tool execution with real-time streaming.

This middleware enables natural conversation flow during tool execution using
the @wrap_tool_call pattern from LangChain middleware:

1. Intercepts tool calls BEFORE execution
2. Streams immediate acknowledgment ("ثانية واحدة معايا...")
3. Executes tool normally
4. Returns result

Perfect for voice agents where silent pauses break user experience.

Based on: https://docs.langchain.com/oss/python/langchain/middleware
"""

import logging
from typing import Callable
import asyncio

from langchain.agents.middleware import AgentMiddleware
from langchain.tools.tool_node import ToolCallRequest
from langchain_core.messages import ToolMessage, AIMessage
from langgraph.types import Command

logger = logging.getLogger(__name__)


# Filler phrases to stream while tools execute (Egyptian Arabic)
FILLER_PHRASES = [
    "ثانية واحدة معايا...",
    "خليني أشوف...",
    "دقيقة صغيرة...",
    "لحظة من فضلك...",
]


class StreamingToolMiddleware(AgentMiddleware):
    """Middleware that streams acknowledgment before executing tools.

    Uses @wrap_tool_call pattern to intercept tool execution and add
    streaming acknowledgment for better UX in voice agents.
    """

    def __init__(self, filler_phrases: list[str] | None = None):
        """Initialize streaming tool middleware.

        Args:
            filler_phrases: Custom phrases to stream (default: Egyptian Arabic)
        """
        super().__init__()
        self.filler_phrases = filler_phrases or FILLER_PHRASES

    async def awrap_tool_call(
        self,
        request: ToolCallRequest,
        handler: Callable[[ToolCallRequest], ToolMessage | Command],
    ) -> ToolMessage | Command:
        """Async wrap tool execution with streaming acknowledgment.

        Flow:
        1. Stream acknowledgment phrase immediately
        2. Execute tool normally via handler()
        3. Return tool result

        Args:
            request: Tool call request with tool_call dict and runtime
            handler: The actual tool execution function (can be sync or async)

        Returns:
            ToolMessage with result or Command for control flow
        """
        tool_name = request.tool_call.get("name", "unknown")
        tool_args = request.tool_call.get("args", {})

        logger.info(f"🎤 Streaming acknowledgment before executing: {tool_name}")

        # Get acknowledgment phrase
        acknowledgment = self.filler_phrases[0]  # "ثانية واحدة معايا..."

        # Stream the acknowledgment through callbacks
        # This will be picked up by LiveKit and spoken immediately
        runtime = request.runtime
        callbacks = runtime.config.get("callbacks")

        if callbacks:
            try:
                # AsyncCallbackManager has on_llm_new_token method directly
                if hasattr(callbacks, "on_llm_new_token"):
                    await callbacks.on_llm_new_token(acknowledgment)
                    logger.info(f"✅ Streamed: '{acknowledgment}'")
            except Exception as e:
                logger.warning(f"Failed to stream acknowledgment: {e}")

        # Execute the tool normally
        logger.info(f"⚙️ Executing tool: {tool_name} with args: {tool_args}")

        try:
            # Handler might be sync or async
            if asyncio.iscoroutinefunction(handler):
                result = await handler(request)
            else:
                result = handler(request)

            logger.info(f"✅ Tool completed: {tool_name}")
            return result

        except Exception as e:
            logger.error(f"❌ Tool execution failed: {tool_name} - {e}")
            raise
