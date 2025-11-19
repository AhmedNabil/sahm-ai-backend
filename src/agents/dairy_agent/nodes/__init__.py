"""Specialized agent nodes for dairy agent system.

Each node is a function that:
- Takes (state: AgentState, runtime: Runtime[Context]) or just (state: AgentState)
- Returns Dict with state updates or modified state
- Loads prompts and renders them with context
- Handles specific workflow responsibilities
"""

from .sales_agent_node import sales_agent_node
from .proactive_optimizer_node import proactive_optimizer_node
from .tool_executor_node import execute_tools

# Parallel execution nodes
from .parallel_data_collector_node import (
    parallel_data_collector_node,
    collect_customer_status,
    collect_available_discounts,
    collect_social_proof,
    aggregate_parallel_data,
)
from .parallel_optimization_node import (
    optimize_discount,
    optimize_delivery_time,
    optimize_order_quantity,
    aggregate_optimizations,
)
from .parallel_workers_node import (
    create_product_recommendations,
    assign_product_workers,
    product_recommendation_worker,
    synthesize_recommendations,
    ProductWorkerState,
)


__all__ = [
    # Original nodes
    "sales_agent_node",
    "proactive_optimizer_node",
    "execute_tools",
    # Parallel data collection
    "parallel_data_collector_node",
    "collect_customer_status",
    "collect_available_discounts",
    "collect_social_proof",
    "aggregate_parallel_data",
    # Parallel optimization
    "optimize_discount",
    "optimize_delivery_time",
    "optimize_order_quantity",
    "aggregate_optimizations",
    # Dynamic workers (orchestrator-worker pattern)
    "create_product_recommendations",
    "assign_product_workers",
    "product_recommendation_worker",
    "synthesize_recommendations",
    "ProductWorkerState",
]
