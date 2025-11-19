"""
🎯 Simple Call Scenario Testing - Live Conversations Only

Run scenarios and see conversations live without AI feedback loop.
"""

import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any

from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich import box

from src.agents.dairy_agent.context import (
    CustomerInfo,
    CustomerOrder,
    SalesContext,
    Product,
    Promotion,
)
from tests.ai_to_ai_evaluation import (
    ConversationEvaluator,
    CUSTOMER_PERSONAS,
    ConversationMetrics,
)

load_dotenv()

# Initialize Rich console
console = Console()


# ═══════════════════════════════════════════════════════════════════════════════
# SCENARIO CONFIGURATIONS (Same as before)
# ═══════════════════════════════════════════════════════════════════════════════


def create_new_customer() -> CustomerInfo:
    """Scenario 1 & 3 & 4: New customer (no order history)"""
    return CustomerInfo(
        id="NEW-001",
        name="عميل جديد",
        phone="01111111111",
        type="new_customer",
        previous_interaction="new_customer",
        total_orders_count=0,
        last_order_date=None,
        last_order_total=0,
        orders=[],
    )


def create_returning_customer() -> CustomerInfo:
    """Scenario 2 & 5 & 6: Returning customer (has order history)"""
    last_order = CustomerOrder(
        id="ORD-9876",
        date=(datetime.now() - timedelta(days=21)).strftime("%Y-%m-%d"),
        total=450.0,
        items=[
            {"product": "لبن المراعي", "quantity": 20},
            {"product": "زبادي", "quantity": 15},
        ],
        status="delivered",
    )

    return CustomerInfo(
        id="RET-001",
        name="أحمد محمود",
        phone="01222222222",
        type="returning",
        previous_interaction="Last order 3 weeks ago",
        total_orders_count=5,
        last_order_date=last_order.date,
        last_order_total=450.0,
        orders=[last_order],
    )


def create_sales_context() -> SalesContext:
    """Standard sales context with products and promotions"""
    products = [
        Product(
            id="P001",
            name="لبن المراعي",
            category="milk",
            price=15.0,
            unit="EGP/liter",
            stock=100,
        ),
        Product(
            id="P002",
            name="زبادي المراعي",
            category="yogurt",
            price=12.0,
            unit="EGP/pack",
            stock=80,
        ),
        Product(
            id="P003",
            name="جبنة قريش",
            category="cheese",
            price=25.0,
            unit="EGP/kg",
            stock=50,
        ),
        Product(
            id="P004",
            name="قشطة",
            category="cream",
            price=30.0,
            unit="EGP/kg",
            stock=40,
        ),
    ]

    promotions = [
        Promotion(
            id="PROMO-001",
            name="عرض الجملة",
            description="خصم 10% على الطلبات فوق 500 جنيه",
            discount_percent=10,
            min_order=500,
            valid_until="2025-12-31",
        ),
        Promotion(
            id="PROMO-002",
            name="عرض العملاء الجدد",
            description="خصم 15% على أول طلب فوق 300 جنيه",
            discount_percent=15,
            min_order=300,
            valid_until="2025-12-31",
        ),
    ]

    return SalesContext(
        available_products=products,
        active_promotions=promotions,
        product_categories=["milk", "yogurt", "cheese", "cream"],
    )


CALL_SCENARIOS = {
    "scenario_1_new_inbound": {
        "name": "سيناريو 1: عميل جديد - اتصل بنا",
        "description": "New customer calls the company",
        "customer": create_new_customer,
        "call_purpose": "inbound_inquiry",
        "customer_starts": True,
        "persona_key": "price_sensitive",
        "opening_message": "السلام عليكم، سمعت عنكم من صاحبي. ممكن تعرفوني على منتجاتكم؟",
    },
    "scenario_2_returning_inbound": {
        "name": "سيناريو 2: عميل موجود - اتصل بنا",
        "description": "Returning customer calls the company",
        "customer": create_returning_customer,
        "call_purpose": "inbound_inquiry",
        "customer_starts": True,
        "persona_key": "quality_seeker",
        "opening_message": "السلام عليكم، أنا أحمد. طلبت منكم قبل كده. عايز أطلب تاني.",
    },
    "scenario_3_new_outbound": {
        "name": "سيناريو 3: عميل جديد - احنا اتصلنا بيه",
        "description": "AI calls new customer (outbound)",
        "customer": create_new_customer,
        "call_purpose": "outbound_sales",
        "customer_starts": False,
        "persona_key": "hesitant_browser",
        "opening_message": None,
    },
    "scenario_4_new_customer_interrupted": {
        "name": "سيناريو 4: عميل جديد - احنا اتصلنا بس هو بدأ الكلام",
        "description": "AI calls but customer speaks first",
        "customer": create_new_customer,
        "call_purpose": "outbound_sales",
        "customer_starts": True,
        "persona_key": "price_sensitive",
        "opening_message": "مين؟ انت اتصلت ليه؟",
    },
    "scenario_5_returning_inbound": {
        "name": "سيناريو 5: عميل موجود - هو اتصل",
        "description": "Returning customer calls",
        "customer": create_returning_customer,
        "call_purpose": "inbound_inquiry",
        "customer_starts": True,
        "persona_key": "ready_buyer",
        "opening_message": "أهلاً، أنا أحمد. طلبت منكم الشهر اللي فات. عايز أطلب تاني بنفس الكمية.",
    },
    "scenario_6_returning_outbound": {
        "name": "سيناريو 6: عميل موجود - احنا اتصلنا بيه",
        "description": "AI calls returning customer (outbound)",
        "customer": create_returning_customer,
        "call_purpose": "outbound_followup",
        "customer_starts": False,
        "persona_key": "competitor_loyal",
        "opening_message": None,
    },
}


# ═══════════════════════════════════════════════════════════════════════════════
# RICH METRICS FORMATTER
# ═══════════════════════════════════════════════════════════════════════════════


def print_metrics_quick(metrics: ConversationMetrics, scenario_name: str):
    """Print quick metrics summary"""

    def get_color(score, threshold_good=80, threshold_ok=60):
        if score >= threshold_good:
            return "green"
        elif score >= threshold_ok:
            return "yellow"
        return "red"

    table = Table(title=f"📊 {scenario_name}", box=box.ROUNDED)
    table.add_column("Metric", style="bold")
    table.add_column("Value", justify="right")
    table.add_column("Status", justify="center")

    table.add_row(
        "Overall Score",
        f"[{get_color(metrics.overall_score)}]{metrics.overall_score:.1f}/100[/]",
        (
            "✅"
            if metrics.overall_score >= 80
            else "⚠️" if metrics.overall_score >= 60 else "❌"
        ),
    )
    table.add_row(
        "Intelligence",
        f"[{get_color(metrics.intelligence_score, 85, 70)}]{metrics.intelligence_score:.1f}%[/]",
        "✅" if metrics.intelligence_score >= 85 else "⚠️",
    )
    table.add_row(
        "Proactive",
        f"[{get_color(metrics.proactive_score, 80, 60)}]{metrics.proactive_score:.1f}%[/]",
        "✅" if metrics.proactive_score >= 80 else "⚠️",
    )
    table.add_row(
        "Conversion",
        f"[{'green' if metrics.conversion_achieved else 'red'}]{'YES' if metrics.conversion_achieved else 'NO'}[/]",
        "✅" if metrics.conversion_achieved else "❌",
    )
    table.add_row(
        "Avg Latency",
        f"[{get_color(100-metrics.avg_turn_latency/30, 80, 50)}]{metrics.avg_turn_latency:.0f}ms[/]",
        (
            "✅"
            if metrics.avg_turn_latency < 500
            else "⚠️" if metrics.avg_turn_latency < 1000 else "❌"
        ),
    )

    console.print(table)


# ═══════════════════════════════════════════════════════════════════════════════
# SIMPLE TEST RUNNER - LIVE CONVERSATIONS ONLY
# ═══════════════════════════════════════════════════════════════════════════════


async def run_scenario_live(
    scenario_key: str, scenario_config: Dict[str, Any]
) -> Dict[str, Any]:
    """Run a scenario and show conversation live without evaluation"""

    # Header
    customer_type = scenario_config["customer"]().type
    header_text = Text()
    header_text.append("📞 ", style="bold blue")
    header_text.append(scenario_config["name"], style="bold cyan")
    header_text.append("\n\n")
    header_text.append(f"Description: ", style="bold")
    header_text.append(f"{scenario_config['description']}\n", style="italic")
    header_text.append(f"Call Purpose: ", style="bold")
    header_text.append(f"{scenario_config['call_purpose']}\n")
    header_text.append(f"Customer Type: ", style="bold")
    header_text.append(
        f"{customer_type}\n",
        style="green" if customer_type == "returning" else "yellow",
    )
    header_text.append(f"Who Starts: ", style="bold")
    header_text.append(
        "Customer 👤" if scenario_config["customer_starts"] else "AI Agent 🤖",
        style="magenta",
    )

    console.print(Panel(header_text, border_style="blue", expand=False))
    console.print()

    # Create context
    customer = scenario_config["customer"]()
    sales_context = create_sales_context()
    persona_key = scenario_config["persona_key"]
    persona = CUSTOMER_PERSONAS[persona_key]

    # Import graph
    from src.agents.dairy_agent.graph import graph as sales_agent_graph
    from langchain_core.messages import HumanMessage, AIMessage
    from langchain.chat_models import init_chat_model
    import time

    # Configure
    graph_config = {
        "configurable": {
            "customer": customer,
            "sales": sales_context,
            "call_purpose": scenario_config["call_purpose"],
            "model": "openai/gpt-4o",
            "max_search_results": 5,
        }
    }

    messages = []
    latencies = []
    turn = 0
    max_turns = persona.max_turns

    console.print("[bold cyan]🗣️  CONVERSATION:[/bold cyan]")
    console.print("─" * 80)

    # First message
    if scenario_config["customer_starts"]:
        opening = scenario_config["opening_message"]
        customer_message = HumanMessage(content=opening)
        messages.append(customer_message)
        console.print(f"\n[bold green]👤 Customer:[/bold green] {opening}")
    else:
        start_time = time.time()
        sales_state = {"messages": []}
        sales_result = await sales_agent_graph.ainvoke(sales_state, config=graph_config)
        latency_ms = (time.time() - start_time) * 1000
        latencies.append(latency_ms)

        sales_message = sales_result["messages"][-1]
        messages.append(sales_message)

        latency_color = (
            "green" if latency_ms < 500 else "yellow" if latency_ms < 1000 else "red"
        )
        console.print(
            f"\n[bold blue]🤖 Sales Agent[/bold blue] [{latency_color}]({latency_ms:.0f}ms)[/{latency_color}]:"
        )
        console.print(f"[white]{sales_message.content}[/white]")
        turn += 1

    # Conversation loop
    customer_model = init_chat_model(
        "gpt-4o-mini", model_provider="openai", temperature=0.7
    )

    while turn < max_turns:
        turn += 1

        # Sales agent responds
        if messages and isinstance(messages[-1], HumanMessage):
            start_time = time.time()
            sales_state = {"messages": messages}
            sales_result = await sales_agent_graph.ainvoke(
                sales_state, config=graph_config
            )
            latency_ms = (time.time() - start_time) * 1000
            latencies.append(latency_ms)

            sales_message = sales_result["messages"][-1]
            messages.append(sales_message)

            latency_color = (
                "green"
                if latency_ms < 500
                else "yellow" if latency_ms < 1000 else "red"
            )
            console.print(
                f"\n[bold blue]🤖 Sales Agent[/bold blue] [{latency_color}]({latency_ms:.0f}ms)[/{latency_color}]:"
            )
            console.print(f"[white]{sales_message.content}[/white]")

            if any(word in sales_message.content.lower() for word in ["شكراً", "وداعاً"]):
                break

        # Customer responds
        system_prompt = f"""You are {persona.name}. Respond in Egyptian Arabic, briefly (1-2 sentences, under 30 words).

Scenario: {scenario_config['description']}
Call type: {scenario_config['call_purpose']}

Turn {turn}/{max_turns}:
- If turn < 3: Show interest, ask questions
- If turn 3-6: {"Show objections: " + ", ".join(persona.objections[:2]) if persona.objections else "Show buying interest"}
- If turn > 6: {"Make decision or end politely" if turn > 8 else "Consider offer"}

Personality: {', '.join(persona.personality_traits)}

{"IMPORTANT: You called them (inbound), be direct about what you want." if scenario_config['customer_starts'] else "IMPORTANT: They called you (outbound), show some skepticism initially."}"""

        customer_response = await customer_model.ainvoke(
            [
                {"role": "system", "content": system_prompt},
                *[
                    {
                        "role": "assistant" if isinstance(m, AIMessage) else "user",
                        "content": m.content,
                    }
                    for m in messages[-4:]
                ],
            ]
        )

        customer_message = HumanMessage(content=customer_response.content)
        messages.append(customer_message)

        console.print(
            f"\n[bold green]👤 Customer:[/bold green] {customer_message.content}"
        )

        if any(
            word in customer_message.content.lower()
            for word in ["شكراً وداعاً", "هكلمكم", "مش مهتم"]
        ):
            break

    console.print("\n" + "─" * 80)
    console.print(f"[bold cyan]✅ Conversation ended after {turn} turns[/bold cyan]")
    console.print("─" * 80 + "\n")

    # Quick evaluation (no feedback)
    console.print("[yellow]⏳ Evaluating...[/yellow]")
    evaluator = ConversationEvaluator()
    metrics = await evaluator.evaluate_conversation(messages, latencies, persona)

    return {
        "scenario": scenario_key,
        "metrics": metrics,
        "customer_type": customer.type,
        "call_type": scenario_config["call_purpose"],
        "turns": turn,
    }


async def run_all_scenarios_live():
    """Run all scenarios and show results live"""

    title = Text(
        "📞 LIVE CALL SCENARIO TESTING", style="bold white on blue", justify="center"
    )
    console.print(Panel(title, border_style="bold blue", padding=(1, 2)))
    console.print()

    results = {}

    for idx, (scenario_key, scenario_config) in enumerate(CALL_SCENARIOS.items(), 1):
        console.print(f"\n[bold yellow]{'═' * 80}[/]")
        console.print(f"[bold yellow]Running Scenario {idx}/6[/]")
        console.print(f"[bold yellow]{'═' * 80}[/]\n")

        result = await run_scenario_live(scenario_key, scenario_config)
        results[scenario_key] = result

        # Show metrics immediately
        print_metrics_quick(result["metrics"], scenario_config["name"])

        console.print("\n")

    # Final summary
    console.print("\n")
    title = Text("📊 FINAL SUMMARY", style="bold white on magenta", justify="center")
    console.print(Panel(title, border_style="bold magenta", padding=(1, 2)))
    console.print()

    all_metrics = [r["metrics"] for r in results.values()]
    avg_overall = sum(m.overall_score for m in all_metrics) / len(all_metrics)
    avg_intelligence = sum(m.intelligence_score for m in all_metrics) / len(all_metrics)
    avg_proactive = sum(m.proactive_score for m in all_metrics) / len(all_metrics)
    conversions = sum(1 for m in all_metrics if m.conversion_achieved)

    summary_table = Table(
        title="🎯 Overall Results",
        box=box.ROUNDED,
        show_header=True,
        header_style="bold cyan",
    )
    summary_table.add_column("Metric", style="bold")
    summary_table.add_column("Value", justify="right")

    summary_table.add_row("Average Score", f"{avg_overall:.1f}/100")
    summary_table.add_row("Intelligence", f"{avg_intelligence:.1f}%")
    summary_table.add_row("Proactive", f"{avg_proactive:.1f}%")
    summary_table.add_row("Conversions", f"{conversions}/{len(results)}")

    console.print(summary_table)
    console.print()

    return results


if __name__ == "__main__":
    asyncio.run(run_all_scenarios_live())
