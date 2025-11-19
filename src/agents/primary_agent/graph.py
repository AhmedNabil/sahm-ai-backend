"""Primary Agent Graph - Multi-Agent Supervisor Pattern using langgraph_supervisor.

This module implements a supervisor-based multi-agent system where:
1. Supervisor Agent - Routes requests to specialized agents (using langgraph_supervisor)
2. Classifier Agent - Identifies customers with parallel DB calls
3. Products Agent - Shows products and recommendations

Testing with 2 agents first, then will add:
4. Orders Agent - Manages cart and order creation
5. Promotions Agent - Handles discounts and offers
6. Conversation Agent - General chat and fallback
"""

import logging
from datetime import UTC, datetime

from langchain.agents import create_agent
from langgraph_supervisor import create_supervisor
from langchain.chat_models import init_chat_model

from src.agents.primary_agent.context import PrimaryContext
from src.agents.primary_agent.state import PrimaryAgentState
from src.agents.primary_agent.prompts.prompt_renderer import render_prompt
from src.agents.primary_agent import tools
from src.agents.primary_agent.nodes.classifier_agent import classifier_agent
from src.agents.primary_agent.nodes.products_agent import (
    products_agent as products_agent_factory,
)
from src.agents.primary_agent.nodes.orders_agent import orders_agent
from src.agents.primary_agent.nodes.promotions_agent import promotions_agent
from src.agents.primary_agent.nodes.conversation_agent import conversation_agent

logger = logging.getLogger(__name__)


# ============================================
# AGENT CREATION FUNCTIONS
# ============================================


# ============================================
# GRAPH CONSTRUCTION
# ============================================


def create_graph(context: PrimaryContext | None = None):
    """Build the complete multi-agent supervisor graph using langgraph_supervisor.

    Graph structure:
        Supervisor → [classifier_agent, products_agent] → Supervisor → END

    Args:
        context: Optional context for configuration (default uses PrimaryContext defaults)

    Returns:
        Compiled LangGraph supervisor workflow
    """
    # Get context with defaults
    if context is None:
        context = PrimaryContext()

    # Parse model string: "openai/gpt-4o" -> "gpt-4o"
    model_str = context.model
    if "/" in model_str:
        model_str = model_str.split("/", 1)[1]

    # Create individual agent graphs
    logger.info("Creating all 5 agents...")
    classifier_graph = classifier_agent(model_str)
    products_graph = products_agent_factory(model_str)
    orders_graph = orders_agent(model_str)
    promotions_graph = promotions_agent(model_str)
    conversation_graph = conversation_agent(model_str)

    # Load supervisor prompt
    supervisor_prompt = render_prompt(
        "supervisor_agent",
        context={
            "system_time": datetime.now(tz=UTC).isoformat(),
            "customer_id": context.customer_id,
            "customer_name": context.customer_name,
            "phone_number": context.phone_number,
            "available_agents": [
                "classifier_agent - تحديد هوية العميل",
                "products_agent - عرض المنتجات",
                "orders_agent - إدارة الطلبات",
                "promotions_agent - العروض والخصومات",
                "conversation_agent - المحادثة العامة",
            ],
            "conversation_history": [],
        },
    )

    # Create supervisor with all 5 agent graphs
    logger.info("Creating supervisor with all 5 agents...")
    supervisor = create_supervisor(
        agents=[
            classifier_graph,
            products_graph,
            orders_graph,
            promotions_graph,
            conversation_graph,
        ],
        model=init_chat_model(model_str, model_provider="openai"),
        prompt=supervisor_prompt,
        parallel_tool_calls=False,  # One agent at a time
        output_mode="full_history",  # Keep full history (deduplication in adapter)
        add_handoff_messages=False,  # ❌ No extra handoff messages (causes duplicates)
        add_handoff_back_messages=False,  # ❌ DISABLED to prevent loop
        supervisor_name="supervisor",
        handoff_tool_prefix="transfer_to_",
        context_schema=PrimaryContext,
    )

    # Compile the supervisor graph WITHOUT interrupt_after for LiveKit compatibility
    logger.info("Compiling supervisor graph...")
    compiled_graph = supervisor.compile(
        interrupt_after=["conversation_agent"]
    )  # ✅ No interrupt_after for LiveKit!
    compiled_graph.name = "PrimaryAgentSupervisor"

    logger.info("✅ Supervisor graph created successfully with 5 agents")
    return compiled_graph


# ============================================
# DEFAULT GRAPH INSTANCE (Lazy Loading)
# ============================================

# Create default instance when module is imported
graph = create_graph()

__all__ = ["graph", "create_graph"]
