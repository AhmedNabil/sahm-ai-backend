"""Parallel optimization node - Runs multiple optimizations simultaneously."""

import logging
from typing import Dict, Any, List
from rich.console import Console
from rich.panel import Panel

from src.agents.dairy_agent.state import AgentState
from src.agents.dairy_agent.tools import (
    get_all_applicable_discounts,
    get_social_proof,
    calculate_optimal_reorder,
)

logger = logging.getLogger(__name__)
console = Console()


def optimize_discount(state: AgentState) -> Dict[str, Any]:
    """
    Parallel optimization task: AI-powered discount strategy
    """
    from langchain_openai import ChatOpenAI

    logger.info("💰 [PARALLEL] Running AI discount optimization...")

    if not state.order_draft:
        logger.info("⏭️ No order draft - skipping discount optimization")
        return {}

    customer_tier = (
        state.customer_info.get("customer_tier", "bronze")
        if state.customer_info
        else "bronze"
    )
    order_total = state.order_draft.get("estimated_total", 0)
    order_quantity = state.order_draft.get("total_quantity", 0)

    logger.info(f"   Customer tier: {customer_tier}")
    logger.info(f"   Order total: {order_total} EGP")
    logger.info(f"   Order quantity: {order_quantity} units")

    available_discounts = get_all_applicable_discounts(
        customer_tier, order_total, order_quantity
    )

    if available_discounts:
        # Use LLM to select and present best discount strategy
        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.3)

        discounts_text = "\n".join(
            [
                f"- {d['type']}: {d['value']}% ({d['reason']})"
                for d in available_discounts
            ]
        )

        strategy_prompt = f"""أنت خبير استراتيجية خصومات. لديك الخصومات المتاحة:

{discounts_text}

معلومات الطلب:
- فئة العميل: {customer_tier}
- إجمالي الطلب: {order_total} جنيه
- كمية المنتجات: {order_quantity}

اختر أفضل استراتيجية خصم واشرح في جملتين:
1. لماذا هذا الخصم هو الأفضل
2. كيف تقدمه للعميل بطريقة مقنعة

أذكر نوع الخصم المختار في بداية ردك."""

        ai_strategy = llm.invoke([{"role": "user", "content": strategy_prompt}])

        # Select best discount (highest value as baseline)
        best_discount = max(available_discounts, key=lambda x: x["value"])
        best_discount["ai_strategy"] = ai_strategy.content

        console.print(
            Panel(
                f"[bold green]✅ AI Discount Strategy:[/bold green]\n"
                f"Type: {best_discount['type']}\n"
                f"Value: {best_discount['value']}%\n"
                f"\n[cyan]{ai_strategy.content}[/cyan]",
                title="💰 Discount Optimization",
                border_style="green",
            )
        )

        logger.info(
            f"✅ AI-optimized discount: {best_discount['value']}% ({best_discount['type']})"
        )

        return {
            "applied_discount": best_discount,
            "discount_auto_applied": True,
        }

    return {}


def optimize_delivery_time(state: AgentState) -> Dict[str, Any]:
    """
    Parallel optimization task: Calculate optimal delivery time
    """
    logger.info("🚚 [PARALLEL] Running delivery time optimization...")

    # Mock implementation - calculate best delivery time based on:
    # - Customer location
    # - Current delivery queue
    # - Product availability

    from datetime import datetime, timedelta

    # Suggest next business day for orders before 2 PM
    current_hour = datetime.now().hour
    if current_hour < 14:
        optimal_delivery = datetime.now() + timedelta(days=1)
    else:
        optimal_delivery = datetime.now() + timedelta(days=2)

    delivery_info = {
        "suggested_date": optimal_delivery.strftime("%Y-%m-%d"),
        "suggested_time": "8:00 AM - 12:00 PM",
        "reason": "أسرع توصيل متاح في منطقتك",
    }

    console.print(
        Panel(
            f"[bold blue]✅ Optimal delivery:[/bold blue]\n"
            f"Date: {delivery_info['suggested_date']}\n"
            f"Time: {delivery_info['suggested_time']}\n"
            f"Reason: {delivery_info['reason']}",
            title="🚚 Delivery Optimization",
            border_style="blue",
        )
    )

    logger.info(f"✅ Optimal delivery: {delivery_info['suggested_date']}")

    return {"optimal_delivery": delivery_info}


def optimize_order_quantity(state: AgentState) -> Dict[str, Any]:
    """
    Parallel optimization task: AI-powered upselling strategy
    """
    from langchain_openai import ChatOpenAI

    logger.info("📦 [PARALLEL] Running AI order quantity optimization...")

    if not state.previous_orders:
        logger.info("⏭️ No previous orders - skipping quantity optimization")
        return {}

    optimal_qty = calculate_optimal_reorder(state.previous_orders)
    current_qty = state.order_draft.get("total_quantity", 0) if state.order_draft else 0

    if optimal_qty > current_qty:
        increase_pct = (
            ((optimal_qty - current_qty) / current_qty * 100) if current_qty > 0 else 0
        )

        # Use LLM to create persuasive upsell message
        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.7)

        upsell_prompt = f"""أنت خبير مبيعات ألبان في مصر. العميل طلب {current_qty} وحدة.

بناءً على تاريخ طلباته، الكمية المثالية هي {optimal_qty} وحدة (زيادة {increase_pct:.0f}%).

اكتب رسالة إقناعية قصيرة (2-3 جمل) تشرح:
1. لماذا الكمية الأكبر أفضل له
2. فائدة عملية واضحة
3. تحفيز لطيف للموافقة

استخدم اللهجة المصرية الطبيعية والودودة."""

        ai_upsell = llm.invoke([{"role": "user", "content": upsell_prompt}])

        upsell_suggestion = {
            "suggested_quantity": optimal_qty,
            "current_quantity": current_qty,
            "increase_percentage": increase_pct,
            "ai_message": ai_upsell.content,
            "reason": "بناءً على تحليل طلباتك السابقة",
        }

        console.print(
            Panel(
                f"[bold cyan]✅ AI Quantity Optimization:[/bold cyan]\n"
                f"Current: {current_qty} units\n"
                f"Suggested: {optimal_qty} units\n"
                f"Increase: {increase_pct:.0f}%\n\n"
                f"[yellow]AI Upsell Message:[/yellow]\n{ai_upsell.content}",
                title="📦 Quantity Optimization",
                border_style="cyan",
            )
        )

        logger.info(f"✅ AI upsell strategy: {current_qty} → {optimal_qty}")

        return {"upsell_suggestion": upsell_suggestion}

    return {}


def aggregate_optimizations(state: AgentState) -> Dict[str, Any]:
    """
    Aggregates all parallel optimization results
    """
    logger.info("🎯 Aggregating parallel optimization results...")

    results = {}

    # Check what optimizations were completed
    if hasattr(state, "applied_discount") and state.applied_discount:
        logger.info(f"✅ Discount applied: {state.applied_discount['value']}%")
        results["optimization_discount"] = True

    if hasattr(state, "optimal_delivery") and state.optimal_delivery:
        logger.info(
            f"✅ Delivery optimized: {state.optimal_delivery['suggested_date']}"
        )
        results["optimization_delivery"] = True

    if hasattr(state, "upsell_suggestion") and state.upsell_suggestion:
        logger.info(
            f"✅ Quantity optimized: +{state.upsell_suggestion['increase_percentage']:.0f}%"
        )
        results["optimization_quantity"] = True

    # Log summary
    completed_optimizations = sum(results.values())
    console.print(
        Panel(
            f"[bold green]✅ Completed {completed_optimizations} optimizations in parallel[/bold green]",
            title="🎯 Optimization Summary",
            border_style="green",
        )
    )

    logger.info(f"✅ All optimizations completed: {completed_optimizations} tasks")

    return {
        "optimizations_complete": True,
        "optimizations_count": completed_optimizations,
    }
