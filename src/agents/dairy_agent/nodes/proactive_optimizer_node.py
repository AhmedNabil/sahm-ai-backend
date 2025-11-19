"""Proactive optimizer node - Auto-applies best discounts and optimizations."""

import logging
from rich.console import Console
from rich.panel import Panel

from src.agents.dairy_agent.state import AgentState
from src.agents.dairy_agent.tools import get_all_applicable_discounts

logger = logging.getLogger(__name__)
console = Console()


def proactive_optimizer_node(state: AgentState) -> AgentState:
    """
    Node that runs proactive optimizations before order confirmation
    Automatically applies best discount, suggests delivery time, etc.
    """
    logger.info("🎯 proactive_optimizer_node invoked")

    if state.order_draft and not state.discount_auto_applied:
        logger.info("💰 Order draft detected - applying best discount...")

        # AUTO: Apply best discount
        customer_tier = state.customer_info.get("tier", "bronze")
        order_total = state.order_draft.get("estimated_total", 0)
        order_quantity = state.order_draft.get("total_quantity", 0)

        logger.info(f"   Customer tier: {customer_tier}")
        logger.info(f"   Order total: {order_total} EGP")
        logger.info(f"   Order quantity: {order_quantity} units")

        available_discounts = get_all_applicable_discounts(
            customer_tier, order_total, order_quantity
        )

        logger.info(f"   Available discounts: {len(available_discounts)}")
        for discount in available_discounts:
            logger.info(
                f"      - {discount['type']}: {discount['value']}% ({discount['reason']})"
            )

        best_discount = max(available_discounts, key=lambda x: x["value"])
        state.applied_discount = best_discount
        state.discount_auto_applied = True

        console.print(
            Panel(
                f"[bold green]✅ Auto-applied best discount:[/bold green]\n"
                f"Type: {best_discount['type']}\n"
                f"Value: {best_discount['value']}%\n"
                f"Reason: {best_discount['reason']}",
                title="💰 Discount Optimization",
                border_style="green",
            )
        )

        logger.info(
            f"✅ Best discount applied: {best_discount['value']}% ({best_discount['reason']})"
        )
    else:
        if not state.order_draft:
            logger.info("⏭️ No order draft - skipping discount optimization")
        elif state.discount_auto_applied:
            logger.info("⏭️ Discount already applied - skipping")

    logger.info("✅ proactive_optimizer_node completed")
    return state
