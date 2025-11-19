"""
Enhanced LangGraph state schema for Cairah following best practices.

This module defines the state management structures for the Cairah primary agent,
including nested state models and the main agent state class.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Literal, Sequence

from langchain_core.messages import AnyMessage
from langgraph.graph import add_messages
from langgraph.managed import IsLastStep
from typing_extensions import Annotated


# ============================================================================
# BASE AGENT STATE CLASSES
# ============================================================================


@dataclass
class PrimaryAgentInputState:
    """
    Defines the input state for the agent, representing a narrower interface
    to the outside world. This class is used to define the initial state and
    structure of incoming data.
    """

    messages: Annotated[Sequence[AnyMessage], add_messages] = field(
        default_factory=list
    )
    """
    Messages tracking the primary execution state of the agent.
    
    Typically accumulates a pattern of:
    1. HumanMessage - user input
    2. AIMessage with .tool_calls - agent picking tool(s) to use to collect information
    3. ToolMessage(s) - the responses (or errors) from the executed tools
    4. AIMessage without .tool_calls - agent responding in unstructured format to the user
    5. HumanMessage - user responds with the next conversational turn
    
    Steps 2-5 may repeat as needed.
    The `add_messages` annotation ensures that new messages are merged with existing ones,
    updating by ID to maintain an "append-only" state unless a message with the same ID is provided.
    """


@dataclass
class PrimaryAgentState(PrimaryAgentInputState):
    """
    Main state schema for Cairah hybrid supervisor graph.

    Best practices implemented:
    - Uses Annotated with reducers for proper state updates
    - Immutable nested objects (dataclasses with frozen=True)
    - Clear documentation for each field
    - Explicit types (no Optional unless truly optional)
    - ISO 8601 strings for timestamps (serializable)
    - Uses modern Python type hints (| instead of Optional/Union)
    """

    # ============================================
    # IDENTIFIERS & METADATA
    # ============================================

    conversation_id: str = field(default="")
    """Unique conversation/session ID"""

    session_start: datetime = field(default_factory=datetime.utcnow)
    """When conversation started"""

    turn_count: int = field(default=0)
    """Number of back-and-forth exchanges (user + assistant pairs)"""

    # ============================================
    # CUSTOMER INFORMATION
    # ============================================

    phone_number: str = field(default="")
    """Customer phone number (primary identifier)"""

    customer_id: str | None = field(default=None)
    """Customer database ID (None for new customers)"""

    customer_name: str | None = field(default=None)
    """Customer's name (Arabic)"""

    customer_type: Literal["new", "returning", "unknown"] = field(default="unknown")
    """Customer classification: new (first time), returning (has history), or unknown"""

    customer_segment: str | None = field(default=None)
    """Customer tier: 'vip', 'regular', 'new', 'inactive'"""

    preferred_language: str = field(default="ar-EG")
    """Language preference - 'ar-EG' for Egyptian Arabic"""

    # Historical context (loaded in parallel)
    order_history: list[dict[str, Any]] = field(default_factory=list)
    """Past orders from database"""

    last_order: dict[str, Any] | None = field(default=None)
    """Most recent order details: {id, items, total, date}"""

    total_orders: int = field(default=0)
    """Total number of historical orders"""

    preferences: dict[str, Any] = field(default_factory=dict)
    """Product preferences and buying patterns"""

    addresses: list[dict[str, Any]] = field(default_factory=list)
    """Saved delivery addresses"""

    # ============================================
    # USER INPUT & CONVERSATION
    # ============================================

    transcription: str = field(default="")
    """Latest user voice input (transcribed from STT - Egyptian Arabic)"""

    current_intent: str = field(default="")
    """Classified intent: 'order', 'inquiry', 'greeting', 'complaint', etc."""

    entities: dict[str, Any] = field(default_factory=dict)
    """Extracted entities: products, quantities, delivery info, etc."""

    # ============================================
    # PRODUCTS & INVENTORY
    # ============================================

    available_products: list[dict[str, Any]] = field(default_factory=list)
    """Products currently in stock"""

    recommended_products: list[dict[str, Any]] = field(default_factory=list)
    """AI-generated product recommendations"""

    product_search_results: list[dict[str, Any]] = field(default_factory=list)
    """Results from product search queries"""

    # ============================================
    # SHOPPING CART & ORDER
    # ============================================

    cart_items: list[dict[str, Any]] = field(default_factory=list)
    """Current order items: [{"product_id": str, "name": str, "quantity": int, "unit": str, "price": float}]"""

    subtotal: float = field(default=0.0)
    """Order subtotal before discounts (in EGP)"""

    discount: float = field(default=0.0)
    """Discount amount applied (in EGP)"""

    total: float = field(default=0.0)
    """Final order total after discounts (in EGP)"""

    promotions_applied: list[dict[str, Any]] = field(default_factory=list)
    """Active promotions: [{"name": str, "type": str, "value": float, "amount": float}]"""

    # Order fulfillment
    current_order_id: str | None = field(default=None)
    """Active order ID in database"""

    delivery_address: dict[str, Any] | None = field(default=None)
    """Selected delivery address"""

    delivery_date: str | None = field(default=None)
    """Requested delivery date (ISO format: YYYY-MM-DD)"""

    delivery_time: str | None = field(default=None)
    """Delivery time slot"""

    payment_method: str | None = field(default=None)
    """Payment method: 'cash', 'card', etc."""

    order_status: str | None = field(default=None)
    """Order status: 'pending', 'confirmed', 'delivered'"""

    # ============================================
    # AGENT ROUTING & CONTROL
    # ============================================

    current_agent: str = field(default="supervisor")
    """Currently active agent"""

    next_action: str = field(default="classify")
    """Next routing decision: 'classify', 'products', 'orders', 'promotions', 'conversation', 'end'"""

    agent_history: list[str] = field(default_factory=list)
    """Sequence of agents that processed this conversation"""

    active_agents: list[str] = field(default_factory=list)
    """Currently running agents (for parallel execution)"""

    completed_agents: list[str] = field(default_factory=list)
    """Finished agents"""

    parallel_tasks: dict[str, str] = field(default_factory=dict)
    """Parallel execution tracking: {task_name: status}"""

    # ============================================
    # RESPONSE GENERATION
    # ============================================

    agent_responses: dict[str, str] = field(default_factory=dict)
    """Individual agent responses: {agent_name: response_text}"""

    final_response: str = field(default="")
    """Combined/final response to user"""

    # ============================================
    # STREAMING CONTROL
    # ============================================

    is_streaming: bool = field(default=False)
    """Flag indicating if currently streaming a response"""

    stream_queue: list[str] = field(default_factory=list)
    """Buffered text chunks waiting to be streamed"""

    # ============================================
    # ERROR HANDLING
    # ============================================

    errors: list[dict[str, Any]] = field(default_factory=list)
    """Error history: [{"agent": str, "error": str, "timestamp": str}]"""

    error: str | None = field(default=None)
    """Latest error message"""

    error_count: int = field(default=0)
    """Number of errors encountered"""

    retry_count: int = field(default=0)
    """Number of retry attempts"""

    # ============================================
    # PERFORMANCE METRICS
    # ============================================

    timings: dict[str, float] = field(default_factory=dict)
    """Agent execution times: {agent_name: duration_ms}"""

    latency_breakdown: dict[str, float] = field(default_factory=dict)
    """Detailed latency measurements per operation (milliseconds)"""

    total_latency: float = field(default=0.0)
    """End-to-end latency (milliseconds)"""

    is_last_step: IsLastStep = field(default=False)
    """
    Indicates whether the current step is the last one before the graph raises an error.

    This is a 'managed' variable, controlled by the state machine rather than user code.
    It is set to 'True' when the step count reaches recursion_limit - 1.
    """

    remaining_steps: int = field(default=25)
    """
    Number of remaining steps the ReAct agent can take before stopping.
    
    Used by create_react_agent to prevent infinite loops. Default is 25 steps.
    Decrements with each agent action/tool call.
    """


# ============================================================================
# EXPORTS
# ============================================================================

__all__ = [
    # Main state classes
    "PrimaryAgentInputState",
    "PrimaryAgentState",
]
