"""Define the state structures for the agent."""

from __future__ import annotations

import operator
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from langchain_core.messages import AnyMessage
from langgraph.graph import add_messages
from langgraph.managed import IsLastStep
from typing_extensions import Annotated, Dict, Sequence, List, Any


@dataclass
class InputState:
    """Defines the input state for the agent, representing a narrower interface to the outside world.

    This class is used to define the initial state and structure of incoming data.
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
s
    Steps 2-5 may repeat as needed.

    The `add_messages` annotation ensures that new messages are merged with existing ones,
    updating by ID to maintain an "append-only" state unless a message with the same ID is provided.
    """


@dataclass
class AgentState(InputState):
    """Represents the complete state of the agent, extending InputState with additional attributes.

    This class can be used to store any information needed throughout the agent's lifecycle.
    """

    is_last_step: IsLastStep = field(default=False)
    """
    Indicates whether the current step is the last one before the graph raises an error.

    This is a 'managed' variable, controlled by the state machine rather than user code.
    It is set to 'True' when the step count reaches recursion_limit - 1.
    """

    customer_info: Dict[str, Any] = field(default_factory=dict)
    previous_orders: List[Dict[str, Any]] = field(default_factory=list)
    memories: List[Dict[str, str]] = field(default_factory=list)
    proactive_suggestions_count: int = field(default=0)
    current_phase: str = field(default="opening")  # 'opening', 'discovery', 'closing'
    order_draft: Dict[str, Any] = field(default_factory=dict)
    call_type: str = field(default="outbound")  # 'inbound' or 'outbound'
    discount_auto_applied: bool = field(default=False)
    pending_tool_calls: List[Dict[str, Any]] = field(default_factory=list)

    # Parallel execution state
    available_discounts: List[Dict[str, Any]] = field(default_factory=list)
    social_proofs: Dict[str, str] = field(default_factory=dict)
    data_collection_complete: bool = field(default=False)

    # Parallel optimization results
    applied_discount: Dict[str, Any] = field(default_factory=dict)
    optimal_delivery: Dict[str, Any] = field(default_factory=dict)
    upsell_suggestion: Dict[str, Any] = field(default_factory=dict)
    optimizations_complete: bool = field(default=False)
    optimizations_count: int = field(default=0)

    # Dynamic worker pattern (orchestrator-worker)
    products_to_recommend: List[str] = field(default_factory=list)
    recommendations: Annotated[List[Dict[str, Any]], operator.add] = field(
        default_factory=list
    )
    sorted_recommendations: List[Dict[str, Any]] = field(default_factory=list)
    proactive_message: str = field(default="")
    recommendations_ready: bool = field(default=False)

    # Additional attributes can be added here as needed.
    # Common examples include:
    # retrieved_documents: List[Document] = field(default_factory=list)
    # extracted_entities: Dict[str, Any] = field(default_factory=dict)
    # api_connections: Dict[str, Any] = field(default_factory=dict)
