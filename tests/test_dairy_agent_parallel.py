"""
Simple test to verify parallel execution patterns work correctly
"""

import pytest
import logging
from src.agents.dairy_agent.graph_parallel import build_parallel_sales_graph
from src.agents.dairy_agent.context import Context

logger = logging.getLogger(__name__)


def test_parallel_graph_builds_successfully():
    """Test that the parallel graph compiles without errors"""
    graph = build_parallel_sales_graph()
    assert graph is not None
    logger.info("✅ Parallel graph builds successfully")


def test_parallel_data_collection():
    """Test Pattern 1: Parallel data collection"""
    graph = build_parallel_sales_graph()

    context = Context(
        customer_id="test_customer",
        session_id="test_session",
        call_id="test_call",
    )

    initial_state = {
        "messages": [{"role": "user", "content": "مرحبا"}],
    }

    result = graph.invoke(
        initial_state,
        config={"configurable": {"context": context}},
    )

    # Verify parallel data collection completed
    assert (
        result.get("data_collection_complete") is True
    ), "Data collection should complete"
    assert "customer_info" in result, "Customer info should be collected"
    assert "available_discounts" in result, "Discounts should be collected"
    assert "social_proofs" in result, "Social proofs should be collected"

    logger.info("✅ Pattern 1: Parallel data collection works")


def test_orchestrator_worker_pattern():
    """Test Pattern 2: Orchestrator-worker with Send API"""
    graph = build_parallel_sales_graph()

    context = Context(
        customer_id="test_customer",
        session_id="test_session",
        call_id="test_call",
    )

    initial_state = {
        "messages": [{"role": "user", "content": "عايز أطلب"}],
        "customer_info": {
            "tier": "gold",
            "low_stock_items": ["لبن", "جبنة"],
        },
    }

    result = graph.invoke(
        initial_state,
        config={"configurable": {"context": context}},
    )

    # Verify orchestrator-worker pattern completed
    assert (
        result.get("recommendations_ready") is True
    ), "Recommendations should be ready"
    assert len(result.get("recommendations", [])) > 0, "Should have worker results"
    assert (
        len(result.get("sorted_recommendations", [])) > 0
    ), "Should have synthesized results"

    logger.info("✅ Pattern 2: Orchestrator-worker pattern works")


def test_parallel_optimization():
    """Test Pattern 3: Parallel optimization tasks"""
    graph = build_parallel_sales_graph()

    context = Context(
        customer_id="test_customer",
        session_id="test_session",
        call_id="test_call",
    )

    initial_state = {
        "messages": [{"role": "user", "content": "عايز أطلب"}],
        "customer_info": {"tier": "gold"},
        "order_draft": {
            "estimated_total": 2000,
            "total_quantity": 30,
        },
        "previous_orders": [
            {"total_quantity": 20},
        ],
    }

    result = graph.invoke(
        initial_state,
        config={"configurable": {"context": context}},
    )

    # Verify parallel optimizations completed
    assert result.get("optimizations_complete") is True, "Optimizations should complete"
    assert result.get("optimizations_count", 0) > 0, "Should have optimization results"

    logger.info("✅ Pattern 3: Parallel optimization works")


def test_state_accumulation_with_operator_add():
    """Test that operator.add correctly accumulates worker results"""
    graph = build_parallel_sales_graph()

    context = Context(
        customer_id="test_customer",
        session_id="test_session",
        call_id="test_call",
    )

    initial_state = {
        "messages": [{"role": "user", "content": "عايز منتجات"}],
        "customer_info": {
            "tier": "gold",
            "low_stock_items": ["لبن", "جبنة", "زبادي"],
        },
    }

    result = graph.invoke(
        initial_state,
        config={"configurable": {"context": context}},
    )

    # Verify all worker results were accumulated
    recommendations = result.get("recommendations", [])
    assert len(recommendations) >= 3, "Should have results from multiple workers"

    logger.info(f"✅ operator.add accumulation works: {len(recommendations)} results")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    test_parallel_graph_builds_successfully()
    test_parallel_data_collection()
    test_orchestrator_worker_pattern()
    test_parallel_optimization()
    test_state_accumulation_with_operator_add()

    print("\n✅ All parallelization tests passed!")
