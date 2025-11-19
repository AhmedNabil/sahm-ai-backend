"""
🎯 Call Scenario Testing Suite

Tests 6 different call scenarios:
1. New customer - customer initiated call
2. Returning customer - customer initiated call
3. New customer - AI initiated call (outbound)
4. New customer - AI initiated but customer started talking
5. Returning customer - customer initiated call
6. Returning customer - AI initiated call (outbound)
"""

import asyncio
import json
from datetime import datetime, timedelta
from typing import Dict, Any
from pathlib import Path

from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.layout import Layout
from rich.text import Text
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich import box

from src.agents.dairy_agent.context import (
    CustomerInfo,
    CustomerOrder,
    SalesContext,
    Product,
    Promotion,
)
from tests.ai_to_ai_evaluation import (
    run_ai_to_ai_test,
    print_metrics_report,
    ConversationEvaluator,
    CustomerPersona,
    CUSTOMER_PERSONAS,
    ConversationMetrics,
)

load_dotenv()

# Initialize Rich console
console = Console()


# ═══════════════════════════════════════════════════════════════════════════════
# SCENARIO CONFIGURATIONS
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


# ═══════════════════════════════════════════════════════════════════════════════
# SCENARIO DEFINITIONS
# ═══════════════════════════════════════════════════════════════════════════════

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
        "opening_message": None,  # AI starts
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
        "opening_message": None,  # AI starts
    },
}


# ═══════════════════════════════════════════════════════════════════════════════
# RICH FORMATTING FUNCTIONS
# ═══════════════════════════════════════════════════════════════════════════════


def print_rich_metrics_report(metrics: ConversationMetrics, scenario_name: str):
    """Print a comprehensive metrics report using Rich formatting"""

    def get_score_color(score, threshold_good=80, threshold_ok=60):
        if score >= threshold_good:
            return "green"
        elif score >= threshold_ok:
            return "yellow"
        return "red"

    def get_status_emoji(score, threshold_good=80, threshold_ok=60):
        if score >= threshold_good:
            return "✅"
        elif score >= threshold_ok:
            return "⚠️"
        return "❌"

    # Main metrics table
    main_table = Table(
        title=f"📊 Metrics Report: {scenario_name}",
        box=box.ROUNDED,
        show_header=True,
        header_style="bold cyan",
    )
    main_table.add_column("Category", style="bold", width=25)
    main_table.add_column("Score", justify="right", width=15)
    main_table.add_column("Status", justify="center", width=10)
    main_table.add_column("Details", width=40)

    # Overall Score
    main_table.add_row(
        "🎯 Overall Score",
        f"[{get_score_color(metrics.overall_score)}]{metrics.overall_score:.1f}/100[/]",
        get_status_emoji(metrics.overall_score),
        f"Target: 80+",
    )

    # Latency
    latency_color = (
        "green"
        if metrics.avg_turn_latency < 500
        else "yellow" if metrics.avg_turn_latency < 1000 else "red"
    )
    main_table.add_row(
        "⚡ Latency",
        f"[{latency_color}]{metrics.avg_turn_latency:.0f}ms[/]",
        (
            "✅"
            if metrics.avg_turn_latency < 500
            else "⚠️" if metrics.avg_turn_latency < 1000 else "❌"
        ),
        f"{metrics.under_500ms_percent:.1f}% under 500ms",
    )

    # Voice Compatibility
    voice_color = get_score_color(metrics.voice_appropriate_percent, 90, 70)
    main_table.add_row(
        "🎙️ Voice Compatibility",
        f"[{voice_color}]{metrics.avg_word_count:.1f} words[/]",
        "✅" if metrics.avg_word_count < 40 else "⚠️",
        f"{metrics.voice_appropriate_percent:.1f}% appropriate",
    )

    # Intelligence
    main_table.add_row(
        "🧠 Intelligence",
        f"[{get_score_color(metrics.intelligence_score, 85, 70)}]{metrics.intelligence_score:.1f}%[/]",
        get_status_emoji(metrics.intelligence_score, 85, 70),
        f"Out-of-context: {metrics.out_of_context_handled}/{metrics.out_of_context_total}",
    )

    # Proactive Behavior
    main_table.add_row(
        "🚀 Proactive Behavior",
        f"[{get_score_color(metrics.proactive_score, 80, 60)}]{metrics.proactive_score:.1f}%[/]",
        get_status_emoji(metrics.proactive_score, 80, 60),
        f"Urgency: {metrics.urgency_created}, Cross-sell: {metrics.cross_sell_attempts}",
    )

    # Sales Performance
    conversion_color = "green" if metrics.conversion_achieved else "red"
    main_table.add_row(
        "💰 Sales Performance",
        f"[{conversion_color}]{'YES' if metrics.conversion_achieved else 'NO'}[/]",
        "✅" if metrics.conversion_achieved else "❌",
        f"Objections: {metrics.objections_handled}/{metrics.objections_handled + metrics.objections_overcome}",
    )

    # LLM Quality
    llm_quality = (
        metrics.avg_response_quality
        + metrics.dialect_consistency
        + metrics.brevity_score
    ) / 3
    main_table.add_row(
        "✨ LLM Quality",
        f"[{get_score_color(llm_quality, 85, 70)}]{llm_quality:.1f}%[/]",
        get_status_emoji(llm_quality, 85, 70),
        f"Phases: {len(metrics.phases_covered)}",
    )

    console.print(main_table)
    console.print()


# ═══════════════════════════════════════════════════════════════════════════════
# AI FEEDBACK AND IMPROVEMENT
# ═══════════════════════════════════════════════════════════════════════════════


async def generate_improvement_suggestions(
    scenario_key: str,
    scenario_name: str,
    metrics: ConversationMetrics,
    messages: list,
    persona: CustomerPersona,
) -> Dict[str, Any]:
    """Generate AI-powered improvement suggestions based on conversation performance"""

    evaluator = ConversationEvaluator()
    suggestions = await evaluator.generate_improvement_suggestions(
        messages=messages,
        metrics=metrics,
        persona=persona,
    )

    # Save to JSON file
    logs_dir = Path("logs")
    logs_dir.mkdir(exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"improvement_suggestions_{scenario_key}_{timestamp}.json"
    filepath = logs_dir / filename

    suggestion_data = {
        "scenario": scenario_key,
        "scenario_name": scenario_name,
        "timestamp": timestamp,
        "current_score": metrics.overall_score,
        "suggestions": {
            "critical_issues": suggestions.critical_issues,
            "quick_wins": suggestions.quick_wins,
            "latency_issues": suggestions.latency_issues,
            "top_3_priorities": suggestions.top_3_priorities,
            "expected_impact": suggestions.expected_impact,
            "suggested_yaml_changes": suggestions.suggested_yaml_changes,
        },
    }

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(suggestion_data, f, ensure_ascii=False, indent=2)

    console.print(f"\n[dim]💾 Saved suggestions to: {filepath}[/dim]\n")

    return suggestion_data


def print_improvement_suggestions(suggestions: Dict[str, Any]):
    """Print AI-generated improvement suggestions using Rich formatting"""

    console.print("\n")
    title = Text(
        "🤖 AI-GENERATED IMPROVEMENT SUGGESTIONS",
        style="bold white on purple",
        justify="center",
    )
    console.print(Panel(title, border_style="bold purple", padding=(1, 2)))
    console.print()

    # Critical Issues
    if suggestions["suggestions"]["critical_issues"]:
        console.print("[bold red]🚨 CRITICAL ISSUES:[/bold red]")
        for i, issue in enumerate(suggestions["suggestions"]["critical_issues"], 1):
            console.print(f"  {i}. [red]{issue}[/red]")
        console.print()

    # Quick Wins
    if suggestions["suggestions"]["quick_wins"]:
        console.print("[bold green]⚡ QUICK WINS:[/bold green]")
        for i, win in enumerate(suggestions["suggestions"]["quick_wins"], 1):
            console.print(f"  {i}. [green]{win}[/green]")
        console.print()

    # Latency Issues
    if suggestions["suggestions"]["latency_issues"]:
        console.print("[bold yellow]⏱️  LATENCY ISSUES:[/bold yellow]")
        for i, issue in enumerate(suggestions["suggestions"]["latency_issues"], 1):
            console.print(f"  {i}. [yellow]{issue}[/yellow]")
        console.print()

    # Top 3 Priorities
    console.print("[bold cyan]🎯 TOP 3 PRIORITIES:[/bold cyan]")
    for i, priority in enumerate(suggestions["suggestions"]["top_3_priorities"], 1):
        console.print(f"  {i}. [cyan]{priority}[/cyan]")
    console.print()

    # Expected Impact
    console.print(
        f"[bold magenta]📈 EXPECTED IMPACT:[/bold magenta] [magenta]{suggestions['suggestions']['expected_impact']}[/magenta]"
    )
    console.print()

    # Suggested YAML Changes
    if suggestions["suggestions"]["suggested_yaml_changes"]:
        console.print("[bold blue]📝 SUGGESTED YAML CHANGES:[/bold blue]")
        console.print(
            Panel(
                suggestions["suggestions"]["suggested_yaml_changes"],
                border_style="blue",
                expand=False,
            )
        )
    console.print()


# ═══════════════════════════════════════════════════════════════════════════════
# CUSTOM TEST RUNNER FOR SCENARIOS
# ═══════════════════════════════════════════════════════════════════════════════


async def run_call_scenario_test(
    scenario_key: str, scenario_config: Dict[str, Any]
) -> Dict[str, Any]:
    """Run a specific call scenario test"""

    # Rich panel for scenario header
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

    # Create customer and sales context
    customer = scenario_config["customer"]()
    sales_context = create_sales_context()
    persona_key = scenario_config["persona_key"]
    persona = CUSTOMER_PERSONAS[persona_key]

    # Import graph here to get fresh context
    from src.agents.dairy_agent.graph import graph as sales_agent_graph
    from langchain_core.messages import HumanMessage, AIMessage
    import time

    # Configure graph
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

    # Handle first message based on who starts
    if scenario_config["customer_starts"]:
        # Customer starts
        opening = scenario_config["opening_message"]
        customer_message = HumanMessage(content=opening)
        messages.append(customer_message)
        console.print(
            f"[bold blue]Turn {turn + 1}[/] [cyan]👤 Customer:[/] {opening}\n"
        )
    else:
        # AI starts (outbound call)
        start_time = time.time()
        sales_state = {"messages": []}
        sales_result = await sales_agent_graph.ainvoke(sales_state, config=graph_config)
        end_time = time.time()

        latency_ms = (end_time - start_time) * 1000
        latencies.append(latency_ms)

        sales_message = sales_result["messages"][-1]
        messages.append(sales_message)

        latency_color = (
            "green" if latency_ms < 500 else "yellow" if latency_ms < 1000 else "red"
        )
        latency_indicator = (
            "✅" if latency_ms < 500 else "⚠️" if latency_ms < 1000 else "❌"
        )
        console.print(
            f"{latency_indicator} [bold blue]Turn 1[/] [green]🤖 Sales Agent[/] [{latency_color}]({latency_ms:.0f}ms)[/]: {sales_message.content}\n"
        )
        turn += 1

    # Continue conversation loop
    from langchain.chat_models import init_chat_model

    customer_model = init_chat_model(
        "gpt-4o-mini", model_provider="openai", temperature=0.7
    )

    while turn < max_turns:
        turn += 1

        # Sales agent responds (if customer just spoke)
        if messages and isinstance(messages[-1], HumanMessage):
            start_time = time.time()
            sales_state = {"messages": messages}
            sales_result = await sales_agent_graph.ainvoke(
                sales_state, config=graph_config
            )
            end_time = time.time()

            latency_ms = (end_time - start_time) * 1000
            latencies.append(latency_ms)

            sales_message = sales_result["messages"][-1]
            messages.append(sales_message)

            latency_color = (
                "green"
                if latency_ms < 500
                else "yellow" if latency_ms < 1000 else "red"
            )
            latency_indicator = (
                "✅" if latency_ms < 500 else "⚠️" if latency_ms < 1000 else "❌"
            )
            console.print(
                f"{latency_indicator} [bold blue]Turn {turn}[/] [green]🤖 Sales Agent[/] [{latency_color}]({latency_ms:.0f}ms)[/]: {sales_message.content}\n"
            )

            # Check for end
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
            f"[bold blue]Turn {turn}[/] [cyan]👤 Customer:[/] {customer_message.content}\n"
        )

        # Check for end
        if any(
            word in customer_message.content.lower()
            for word in ["شكراً وداعاً", "هكلمكم", "مش مهتم"]
        ):
            break

    console.print(
        Panel(
            f"[bold green]✅ Conversation ended after {turn} turns[/]",
            border_style="green",
            expand=False,
        )
    )
    console.print()

    # Evaluate
    with console.status(
        "[bold cyan]Evaluating conversation with AI...", spinner="dots"
    ):
        evaluator = ConversationEvaluator()
        metrics = await evaluator.evaluate_conversation(messages, latencies, persona)

    return {
        "scenario": scenario_key,
        "metrics": metrics,
        "customer_type": customer.type,
        "call_type": scenario_config["call_purpose"],
        "turns": turn,
        "messages": messages,  # Return messages for AI feedback
        "persona": persona,  # Return persona for AI feedback
    }


async def run_all_call_scenarios(
    generate_feedback: bool = True, feedback_for_low_scores_only: bool = True
):
    """Run all 6 call scenarios and compare results

    Args:
        generate_feedback: Whether to generate AI improvement suggestions
        feedback_for_low_scores_only: Only generate feedback for scenarios with score < 70
    """

    # Title banner
    title = Text(
        "📞 CALL SCENARIO TESTING SUITE", style="bold white on blue", justify="center"
    )
    console.print(Panel(title, border_style="bold blue", padding=(1, 2)))
    console.print()

    if generate_feedback:
        console.print("[bold cyan]🤖 AI Feedback Loop: ENABLED[/bold cyan]")
        if feedback_for_low_scores_only:
            console.print(
                "[dim]   (Generating suggestions only for scenarios with score < 70)[/dim]"
            )
        console.print()

    results = {}

    for idx, (scenario_key, scenario_config) in enumerate(CALL_SCENARIOS.items(), 1):
        console.print(f"\n[bold yellow]{'─' * 80}[/]")
        console.print(f"[bold yellow]Running Scenario {idx}/6[/]")
        console.print(f"[bold yellow]{'─' * 80}[/]\n")

        result = await run_call_scenario_test(scenario_key, scenario_config)
        results[scenario_key] = result

        # Print metrics report with rich formatting
        print_rich_metrics_report(result["metrics"], scenario_config["name"])

        # Generate AI improvement suggestions if enabled
        if generate_feedback:
            should_generate = True
            if feedback_for_low_scores_only and result["metrics"].overall_score >= 70:
                should_generate = False
                console.print(
                    f"[dim]✓ Score {result['metrics'].overall_score:.1f}/100 is good, skipping feedback generation[/dim]\n"
                )

            if should_generate:
                console.print(
                    "\n[bold purple]🤖 Generating AI improvement suggestions...[/bold purple]"
                )
                suggestions = await generate_improvement_suggestions(
                    scenario_key=scenario_key,
                    scenario_name=scenario_config["name"],
                    metrics=result["metrics"],
                    messages=result["messages"],
                    persona=result["persona"],
                )
                result["suggestions"] = suggestions
                print_improvement_suggestions(suggestions)

        # Brief pause
        await asyncio.sleep(
            1
        )  # ═══════════════════════════════════════════════════════════════════════════
    # COMPARATIVE ANALYSIS
    # ═══════════════════════════════════════════════════════════════════════════

    console.print("\n")
    title = Text(
        "📊 COMPARATIVE ANALYSIS", style="bold white on magenta", justify="center"
    )
    console.print(Panel(title, border_style="bold magenta", padding=(1, 2)))
    console.print()

    # Overall stats
    all_metrics = [r["metrics"] for r in results.values()]
    avg_overall = sum(m.overall_score for m in all_metrics) / len(all_metrics)
    avg_intelligence = sum(m.intelligence_score for m in all_metrics) / len(all_metrics)
    avg_proactive = sum(m.proactive_score for m in all_metrics) / len(all_metrics)
    avg_latency = sum(m.avg_turn_latency for m in all_metrics) / len(all_metrics)
    conversions = sum(1 for m in all_metrics if m.conversion_achieved)

    # Overall performance table
    overall_table = Table(
        title="🎯 Overall Performance",
        box=box.ROUNDED,
        show_header=True,
        header_style="bold cyan",
    )
    overall_table.add_column("Metric", style="bold")
    overall_table.add_column("Value", justify="right")
    overall_table.add_column("Status", justify="center")

    def get_score_color(score, threshold_good=80, threshold_ok=60):
        if score >= threshold_good:
            return "green"
        elif score >= threshold_ok:
            return "yellow"
        return "red"

    def get_status_emoji(score, threshold_good=80, threshold_ok=60):
        if score >= threshold_good:
            return "✅"
        elif score >= threshold_ok:
            return "⚠️"
        return "❌"

    overall_table.add_row(
        "Average Score",
        f"[{get_score_color(avg_overall)}]{avg_overall:.1f}/100[/]",
        get_status_emoji(avg_overall),
    )
    overall_table.add_row(
        "Intelligence Score",
        f"[{get_score_color(avg_intelligence, 85, 70)}]{avg_intelligence:.1f}%[/]",
        get_status_emoji(avg_intelligence, 85, 70),
    )
    overall_table.add_row(
        "Proactive Score",
        f"[{get_score_color(avg_proactive, 80, 60)}]{avg_proactive:.1f}%[/]",
        get_status_emoji(avg_proactive, 80, 60),
    )

    latency_color = (
        "green" if avg_latency < 500 else "yellow" if avg_latency < 1000 else "red"
    )
    latency_status = "✅" if avg_latency < 500 else "⚠️" if avg_latency < 1000 else "❌"
    overall_table.add_row(
        "Average Latency", f"[{latency_color}]{avg_latency:.0f}ms[/]", latency_status
    )
    overall_table.add_row(
        "Total Conversions",
        f"[{'green' if conversions >= 4 else 'yellow' if conversions >= 2 else 'red'}]{conversions}/{len(results)}[/]",
        "✅" if conversions >= 4 else "⚠️" if conversions >= 2 else "❌",
    )

    console.print(overall_table)
    console.print()

    # By customer type
    new_customer_scores = [
        r["metrics"].overall_score
        for r in results.values()
        if r["customer_type"] == "new_customer"
    ]
    returning_scores = [
        r["metrics"].overall_score
        for r in results.values()
        if r["customer_type"] == "returning"
    ]

    customer_table = Table(
        title="👥 Performance by Customer Type",
        box=box.ROUNDED,
        show_header=True,
        header_style="bold yellow",
    )
    customer_table.add_column("Customer Type", style="bold")
    customer_table.add_column("Count", justify="center")
    customer_table.add_column("Avg Score", justify="right")
    customer_table.add_column("Status", justify="center")

    new_avg = sum(new_customer_scores) / len(new_customer_scores)
    returning_avg = sum(returning_scores) / len(returning_scores)

    customer_table.add_row(
        "New Customers",
        str(len(new_customer_scores)),
        f"[{get_score_color(new_avg)}]{new_avg:.1f}/100[/]",
        get_status_emoji(new_avg),
    )
    customer_table.add_row(
        "Returning Customers",
        str(len(returning_scores)),
        f"[{get_score_color(returning_avg)}]{returning_avg:.1f}/100[/]",
        get_status_emoji(returning_avg),
    )

    console.print(customer_table)
    console.print()

    # By call direction
    inbound_scores = [
        r["metrics"].overall_score
        for r in results.values()
        if "inbound" in r["call_type"]
    ]
    outbound_scores = [
        r["metrics"].overall_score
        for r in results.values()
        if "outbound" in r["call_type"]
    ]

    call_table = Table(
        title="📞 Performance by Call Direction",
        box=box.ROUNDED,
        show_header=True,
        header_style="bold green",
    )
    call_table.add_column("Call Type", style="bold")
    call_table.add_column("Count", justify="center")
    call_table.add_column("Avg Score", justify="right")
    call_table.add_column("Status", justify="center")

    inbound_avg = sum(inbound_scores) / len(inbound_scores)
    outbound_avg = sum(outbound_scores) / len(outbound_scores)

    call_table.add_row(
        "Inbound (Customer called)",
        str(len(inbound_scores)),
        f"[{get_score_color(inbound_avg)}]{inbound_avg:.1f}/100[/]",
        get_status_emoji(inbound_avg),
    )
    call_table.add_row(
        "Outbound (AI called)",
        str(len(outbound_scores)),
        f"[{get_score_color(outbound_avg)}]{outbound_avg:.1f}/100[/]",
        get_status_emoji(outbound_avg),
    )

    console.print(call_table)
    console.print()

    # Individual scenario scores
    scenario_table = Table(
        title="📋 Individual Scenario Performance",
        box=box.DOUBLE_EDGE,
        show_header=True,
        header_style="bold blue",
    )
    scenario_table.add_column("Scenario", style="bold", width=40)
    scenario_table.add_column("Score", justify="right")
    scenario_table.add_column("Intelligence", justify="right")
    scenario_table.add_column("Proactive", justify="right")
    scenario_table.add_column("Conversion", justify="center")
    scenario_table.add_column("Latency", justify="right")

    for scenario_key, result in results.items():
        scenario_name = CALL_SCENARIOS[scenario_key]["name"]
        metrics = result["metrics"]

        scenario_table.add_row(
            scenario_name,
            f"[{get_score_color(metrics.overall_score)}]{metrics.overall_score:.1f}/100[/]",
            f"[{get_score_color(metrics.intelligence_score, 85, 70)}]{metrics.intelligence_score:.1f}%[/]",
            f"[{get_score_color(metrics.proactive_score, 80, 60)}]{metrics.proactive_score:.1f}%[/]",
            "✅" if metrics.conversion_achieved else "❌",
            f"[{get_score_color(100 - metrics.avg_turn_latency/30, 80, 50)}]{metrics.avg_turn_latency:.0f}ms[/]",
        )

    console.print(scenario_table)
    console.print()

    return results


if __name__ == "__main__":
    asyncio.run(run_all_call_scenarios())
