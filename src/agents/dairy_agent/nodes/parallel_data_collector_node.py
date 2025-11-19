"""Parallel data collection node - Gathers all necessary data simultaneously."""

import logging
from typing import Dict, Any
from langgraph.runtime import Runtime

from src.agents.dairy_agent.state import AgentState
from src.agents.dairy_agent.context import Context, analyze_customer_status
from src.agents.dairy_agent.tools import (
    get_all_applicable_discounts,
    get_social_proof,
)

logger = logging.getLogger(__name__)


def parallel_data_collector_node(
    state: AgentState, runtime: Runtime[Context]
) -> Dict[str, Any]:
    """
    Collects all necessary data in parallel at the start of conversation.

    This node runs multiple data fetching operations simultaneously:
    - Customer status analysis
    - Available discounts
    - Social proof for popular products
    - Previous order history

    All operations are independent and can run in parallel.
    """
    logger.info("🔄 parallel_data_collector_node invoked")

    context = runtime.context
    customer_id = (
        context.customer.id if (context and context.customer) else "test_customer"
    )

    # In a real implementation, these would be async calls
    # For now, they're structured to be called in parallel by the graph

    # This node prepares data that will be collected by parallel sub-nodes
    return {
        "current_phase": "data_collection",
    }


def collect_customer_status(
    state: AgentState, runtime: Runtime[Context]
) -> Dict[str, Any]:
    """Parallel sub-node: Collect customer status (FAST - no LLM)"""
    logger.info("📊 Collecting customer status...")

    context = runtime.context

    # Use the actual customer info from context
    if not context or not context.customer:
        logger.warning("⚠️ No customer context available, using defaults")
        return {
            "customer_info": {
                "customer_tier": "bronze",
                "is_new_customer": True,
            }
        }

    # Analyze customer using real data from context
    customer_status = analyze_customer_status(context.customer)

    # Convert CustomerStatus to dict for state
    customer_info = {
        "customer_tier": customer_status.customer_tier,
        "is_new_customer": customer_status.is_new_customer,
        "days_since_last_order": customer_status.days_since_last_order,
        "calculated_stock_level": customer_status.calculated_stock_level,
        "average_reorder_days": customer_status.average_reorder_days,
        "low_stock_items": customer_status.low_stock_items,
        "should_trigger_proactive": customer_status.should_trigger_proactive,
        "proactive_message_type": customer_status.proactive_message_type,
    }

    logger.info(
        f"✅ Customer: {customer_status.customer_tier} (New: {customer_status.is_new_customer})"
    )

    return {"customer_info": customer_info}


def collect_available_discounts(
    state: AgentState, runtime: Runtime[Context]
) -> Dict[str, Any]:
    """Parallel sub-node: Collect available discounts"""
    logger.info("💰 Collecting available discounts...")

    # Use existing customer info or defaults
    customer_tier = (
        state.customer_info.get("customer_tier", "bronze")
        if state.customer_info
        else "bronze"
    )
    order_total = (
        state.order_draft.get("estimated_total", 1000) if state.order_draft else 1000
    )
    order_quantity = (
        state.order_draft.get("total_quantity", 20) if state.order_draft else 20
    )

    discounts = get_all_applicable_discounts(customer_tier, order_total, order_quantity)
    logger.info(f"✅ Found {len(discounts)} available discounts")

    return {"available_discounts": discounts}


def collect_social_proof(
    state: AgentState, runtime: Runtime[Context]
) -> Dict[str, Any]:
    """Parallel sub-node: Collect social proof (FAST - no LLM)"""
    logger.info("🌟 Collecting social proof...")

    # Get social proof for top products
    products = ["لبن كامل الدسم", "جبنة موتزاريلا", "زبادي"]
    social_proofs = {}

    for product in products:
        raw_proof = get_social_proof(product)
        social_proofs[product] = {"raw": raw_proof}

    logger.info(f"✅ Collected social proof for {len(social_proofs)} products")
    return {"social_proofs": social_proofs}


def aggregate_parallel_data(state: AgentState) -> Dict[str, Any]:
    """Aggregates all parallel data collection results"""
    logger.info("📦 Aggregating parallel data collection results...")

    # All parallel nodes have written their results to state
    # This node just logs and confirms completion

    logger.info(f"✅ Customer info: {bool(state.customer_info)}")
    logger.info(f"✅ Available discounts: {len(state.available_discounts)}")
    logger.info(f"✅ Social proofs: {len(state.social_proofs)}")

    return {
        "current_phase": "opening",
        "data_collection_complete": True,
    }
