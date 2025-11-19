"""Custom LangGraph adapter for LiveKit with runtime context support.

Based on Ahmad's adapter: https://github.com/ahmad2b/langgraph-voice-call-agent

Key features:
1. Runtime context passing to LangGraph nodes
2. Message deduplication
3. Clean message streaming without artifacts
"""

import logging
from typing import Any, Optional, List, Dict

from langchain_core.messages import (
    AIMessage,
    BaseMessageChunk,
    HumanMessage,
    SystemMessage,
)
from langgraph.pregel import Pregel
from livekit.agents import llm
from livekit.agents.types import APIConnectOptions
from livekit.agents.utils import shortuuid

logger = logging.getLogger(__name__)


class LangGraphStream(llm.LLMStream):
    """LLMStream that extracts agent responses from LangGraph supervisor."""

    def __init__(
        self,
        llm_adapter: llm.LLM,
        *,
        chat_ctx: llm.ChatContext,
        tools: list,
        conn_options: APIConnectOptions,
        graph: Pregel,
        context: Optional[Any] = None,
    ):
        super().__init__(
            llm_adapter, chat_ctx=chat_ctx, tools=tools, conn_options=conn_options
        )
        self._graph = graph
        self._context = context

    async def _run(self):
        """Stream LangGraph execution and emit LiveKit ChatChunks."""
        state = self._chat_ctx_to_state()

        # Track BOTH message IDs and content to prevent duplicates
        messages_sent = set()  # message IDs
        content_sent = set()  # actual content strings

        try:
            # Use "values" mode to get complete state updates, not streaming chunks
            async for chunk in self._graph.astream(
                state,
                config=self._llm._config,
                context=self._context,
                stream_mode="values",  # Get complete messages, not token-by-token
            ):
                # Get the last message from the state
                messages = chunk.get("messages", [])
                if not messages:
                    continue

                message = messages[-1]
                message_id = getattr(message, "id", None)

                # Enhanced logging
                if logger.isEnabledFor(logging.DEBUG):
                    logger.debug(
                        f"📨 Message | ID: {message_id}, "
                        f"Type: {type(message).__name__}, "
                        f"Has tool_calls: {hasattr(message, 'tool_calls') and bool(message.tool_calls)}, "
                        f"Content preview: {str(getattr(message, 'content', ''))[:80]}..."
                    )

                # Only convert AIMessages with content
                # Skip: tool calls, empty content, and duplicates (by ID AND content)
                if (
                    isinstance(message, AIMessage)
                    and message.content
                    and not message.tool_calls
                ):
                    content_key = f"{message_id}:{message.content}"

                    if content_key not in content_sent:
                        content_sent.add(content_key)

                        if chunk_to_send := await self._to_livekit_chunk(message):
                            logger.info(
                                f"📤 Sending chunk (ID: {message_id}): "
                                f"{chunk_to_send.delta.content[:100] if chunk_to_send.delta.content else 'empty'}"
                            )
                            self._event_ch.send_nowait(chunk_to_send)

        except Exception as e:
            logger.error(f"❌ Error in LangGraph stream: {e}", exc_info=True)
            # Re-raise to let LiveKit handle it properly
            raise

    def _chat_ctx_to_state(self) -> Dict[str, Any]:
        """
        Convert LiveKit ChatContext to LangGraph state.

        Returns:
            State dict with 'messages' key and customer context
        """
        messages: List[AIMessage | HumanMessage | SystemMessage] = []

        for item in getattr(self._chat_ctx, "items", []):
            if getattr(item, "type", None) != "message":
                continue

            role = getattr(item, "role", None)
            text_content = getattr(item, "text_content", None)

            if not text_content:
                continue

            # Convert to LangChain message types
            if role == "assistant":
                messages.append(AIMessage(content=text_content))
            elif role == "user":
                messages.append(HumanMessage(content=text_content))
            elif role in ["system", "developer"]:
                messages.append(SystemMessage(content=text_content))

        # Build state with messages AND customer context from runtime context
        state = {"messages": messages}

        # Extract customer_info from context and convert to dict
        if self._context and hasattr(self._context, "customer"):
            customer = self._context.customer
            if customer:
                # Convert CustomerInfo object to dict for template
                state["customer_info"] = {
                    "id": customer.id,
                    "name": customer.name,
                    "type": customer.type,
                    "phone": getattr(customer, "phone", None),
                    "total_orders_count": customer.total_orders_count,
                    "last_order_date": (
                        str(customer.last_order_date)
                        if customer.last_order_date
                        else None
                    ),
                    "last_order_total": customer.last_order_total,
                }

                # Convert orders to list of dicts
                if hasattr(customer, "orders") and customer.orders:
                    state["previous_orders"] = [
                        {
                            "date": str(order.date) if hasattr(order, "date") else None,
                            "total_quantity": (
                                order.total_quantity
                                if hasattr(order, "total_quantity")
                                else 0
                            ),
                            "total_amount": (
                                order.total_amount
                                if hasattr(order, "total_amount")
                                else 0
                            ),
                            "items": order.items if hasattr(order, "items") else [],
                        }
                        for order in customer.orders
                    ]

        return state

    @staticmethod
    async def _to_livekit_chunk(
        msg: BaseMessageChunk | str | None,
    ) -> llm.ChatChunk | None:
        """
        Convert LangGraph message to LiveKit ChatChunk.

        Args:
            msg: Message from LangGraph (string or message object)

        Returns:
            ChatChunk or None if conversion fails
        """
        if msg is None:
            return None

        content = None
        request_id = None

        # Handle string directly
        if isinstance(msg, str):
            content = msg.strip()

        # Handle message object with content attribute
        elif hasattr(msg, "content") and isinstance(msg.content, str):
            content = msg.content.strip()
            request_id = getattr(msg, "id", None)

        # Validate content exists and is not empty
        if not content:
            return None

        return llm.ChatChunk(
            id=request_id or shortuuid(),
            delta=llm.ChoiceDelta(role="assistant", content=content),
        )


class LangGraphAdapter(llm.LLM):
    """
    LiveKit LLM adapter for LangGraph with runtime context support.

    Features:
    - Runtime context passing to graph nodes
    - Message deduplication
    - Clean message streaming (AIMessages only)
    """

    def __init__(
        self,
        graph: Pregel,
        config: Optional[Dict[str, Any]] = None,
        context: Optional[Any] = None,
    ):
        """
        Initialize LangGraph adapter.

        Args:
            graph: Compiled LangGraph graph
            config: LangGraph configuration (thread_id, etc.)
            context: Context object to pass to graph nodes (runtime context)
        """
        super().__init__()
        self._graph = graph
        self._config = config or {}
        self._context = context

        logger.info(
            f"✅ LangGraphAdapter initialized | "
            f"Config keys: {list(self._config.get('configurable', {}).keys())} | "
            f"Context: {type(context).__name__ if context else 'None'}"
        )

    def chat(
        self,
        *,
        chat_ctx: llm.ChatContext,
        tools: Optional[list] = None,
        **kwargs,
    ) -> LangGraphStream:
        """
        Create a streaming chat session.

        Args:
            chat_ctx: LiveKit chat context
            tools: Optional list of tools (not used in LangGraph)
            **kwargs: Additional options

        Returns:
            LangGraphStream instance
        """
        return LangGraphStream(
            self,
            chat_ctx=chat_ctx,
            tools=tools or [],
            conn_options=kwargs.get("conn_options", {}),
            graph=self._graph,
            context=self._context,
        )

    def update_config(self, new_config: Dict[str, Any]) -> None:
        """Update adapter configuration (e.g., thread_id)."""
        self._config.update(new_config)
        logger.info(f"🔄 Config updated | Keys: {list(new_config.keys())}")
