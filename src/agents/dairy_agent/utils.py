"""Utility & helper functions for dairy agent."""

import logging
import os
import yaml
from jinja2 import Environment, FileSystemLoader
from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box

from src.agents.dairy_agent.state import AgentState
from src.agents.dairy_agent.context import Context

logger = logging.getLogger(__name__)
console = Console()


def get_message_text(msg: BaseMessage) -> str:
    """Get the text content of a message."""
    content = msg.content
    if isinstance(content, str):
        return content
    elif isinstance(content, dict):
        return content.get("text", "")
    else:
        txts = [c if isinstance(c, str) else (c.get("text") or "") for c in content]
        return "".join(txts).strip()


def load_chat_model(fully_specified_name: str) -> BaseChatModel:
    """Load a chat model from a fully specified name.

    Args:
        fully_specified_name (str): String in the format 'provider/model'.
    """
    provider, model = fully_specified_name.split("/", maxsplit=1)
    return init_chat_model(model, model_provider=provider)


def load_config_and_template():
    """Load YAML config and Jinja2 template"""
    # Get the directory where this file is located
    current_dir = os.path.dirname(os.path.abspath(__file__))
    prompts_dir = os.path.join(current_dir, "prompts")

    # Load YAML config
    config_path = os.path.join(prompts_dir, "temp.yaml")
    with open(config_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    # Try to load latest feedback if exists
    try:
        feedback_files = [
            f
            for f in os.listdir(prompts_dir)
            if f.startswith("feedback_") and f.endswith(".yaml")
        ]
        if feedback_files:
            # Get most recent feedback file
            latest_feedback = sorted(feedback_files)[-1]
            feedback_path = os.path.join(prompts_dir, latest_feedback)
            with open(feedback_path, "r", encoding="utf-8") as f:
                feedback_data = yaml.safe_load(f)
                config["feedback"] = feedback_data.get("feedback", None)
                logger.info(f"✅ Loaded feedback from: {latest_feedback}")
    except Exception as e:
        logger.debug(f"No feedback file loaded: {e}")

    # Setup Jinja2 environment
    env = Environment(loader=FileSystemLoader(prompts_dir))
    template = env.get_template("temp.j2")

    return config, template


def detect_phase(state: AgentState) -> str:
    """
    Detect current conversation phase for hybrid adaptive mode
    """
    message_count = len(state.messages)

    # Simple heuristic - can be made more sophisticated
    if message_count <= 2:
        return "opening"
    elif state.order_draft:
        return "closing"
    else:
        return "discovery"


def log_context_info(context: Context | None) -> None:
    """Log comprehensive context information for debugging"""
    # Handle None context
    if context is None:
        console.print("\n" + "=" * 100)
        console.print(
            Panel.fit(
                "[bold yellow]⚠️  WARNING: Context is None[/bold yellow]",
                border_style="yellow",
            )
        )
        return

    console.print(
        Panel.fit(
            "[bold cyan on black]🔥🔥🔥 DAIRY AGENT CONTEXT - RUNTIME DATA 🔥🔥🔥[/bold cyan on black]",
            border_style="bright_cyan",
            padding=(1, 3),
        )
    )

    # Customer Information Table
    if context.customer:
        customer_table = Table(
            title="👤 Customer Information", box=box.ROUNDED, show_header=True
        )
        customer_table.add_column("Field", style="cyan", width=20)
        customer_table.add_column("Value", style="green")

        customer_table.add_row("Name", str(context.customer.name))
        customer_table.add_row("ID", str(context.customer.id))
        customer_table.add_row("Type", str(context.customer.type))
        customer_table.add_row("Total Orders", str(context.customer.total_orders_count))
        customer_table.add_row(
            "Last Order Date", str(context.customer.last_order_date or "N/A")
        )
        customer_table.add_row(
            "Last Order Total", f"{context.customer.last_order_total} EGP"
        )

        console.print(customer_table)

    # Sales Context Table
    if context.sales:
        sales_table = Table(title="🛒 Sales Context", box=box.ROUNDED, show_header=True)
        sales_table.add_column("Metric", style="cyan", width=25)
        sales_table.add_column("Count", style="yellow")

        sales_table.add_row(
            "Available Products", str(len(context.sales.available_products))
        )
        sales_table.add_row(
            "Active Promotions", str(len(context.sales.active_promotions))
        )
        sales_table.add_row(
            "Product Categories", str(len(context.sales.product_categories))
        )

        console.print(sales_table)

    # Customer Status Table
    if hasattr(context, "customer_status") and context.customer_status:
        status_table = Table(
            title="📊 Customer Status (Proactive Intelligence)",
            box=box.ROUNDED,
            show_header=True,
        )
        status_table.add_column("Metric", style="cyan", width=30)
        status_table.add_column("Value", style="magenta")

        status_table.add_row(
            "Days Since Last Order",
            str(
                context.customer_status.days_since_last_order
                if hasattr(context.customer_status, "days_since_last_order")
                else "N/A"
            ),
        )
        status_table.add_row(
            "Stock Level",
            f"{context.customer_status.calculated_stock_level if hasattr(context.customer_status, 'calculated_stock_level') else 0}%",
        )
        status_table.add_row(
            "Customer Tier",
            str(
                context.customer_status.customer_tier
                if hasattr(context.customer_status, "customer_tier")
                else "N/A"
            ),
        )
        status_table.add_row(
            "Is New Customer",
            str(
                context.customer_status.is_new_customer
                if hasattr(context.customer_status, "is_new_customer")
                else False
            ),
        )

        console.print(status_table)

    # Configuration Info
    config_table = Table(title="⚙️ Configuration", box=box.ROUNDED, show_header=True)
    config_table.add_column("Setting", style="cyan", width=25)
    config_table.add_column("Value", style="white")

    config_table.add_row("Model", context.model)
    config_table.add_row("Call Purpose", context.call_purpose)
    config_table.add_row("Agent Mode", context.agent_mode)

    console.print(config_table)
    console.print("=" * 100 + "\n")


def render_system_prompt(
    state: AgentState, config: dict, template, context: Context
) -> str:
    """Render the system prompt with current state"""

    logger.info("\n" + "=" * 100)
    logger.info("🎨 STARTING PROMPT RENDERING PROCESS")
    logger.info("=" * 100)

    # Detect current phase
    current_phase = detect_phase(state)
    logger.info(f"📍 Detected Phase: {current_phase}")

    # Log customer_info details BEFORE rendering
    console.print("\n" + "=" * 100)
    console.print(
        Panel.fit(
            "[bold cyan]📋 TEMPLATE VARIABLES - BEFORE RENDERING[/bold cyan]",
            border_style="cyan",
        )
    )

    # Customer Info Table
    customer_info_table = Table(
        title="👤 Customer Info (Passed to Template)", box=box.ROUNDED, show_header=True
    )
    customer_info_table.add_column("Field", style="cyan", width=25)
    customer_info_table.add_column("Value", style="yellow")
    customer_info_table.add_column("Type", style="magenta", width=15)

    logger.info("👤 Customer Info Details:")
    for key, value in state.customer_info.items():
        value_str = str(value)[:100]  # Truncate long values
        customer_info_table.add_row(key, value_str, type(value).__name__)
        logger.info(f"   - {key}: {value_str} ({type(value).__name__})")

    console.print(customer_info_table)

    # Previous Orders Table
    orders_table = Table(
        title="📦 Previous Orders (Passed to Template)",
        box=box.ROUNDED,
        show_header=True,
    )
    orders_table.add_column("Index", style="cyan", width=10)
    orders_table.add_column("Order Summary", style="green")

    logger.info(f"📦 Previous Orders Count: {len(state.previous_orders)}")
    for idx, order in enumerate(state.previous_orders):
        order_summary = (
            f"Date: {order.get('date', 'N/A')}, Qty: {order.get('total_quantity', 0)}"
        )
        orders_table.add_row(str(idx), order_summary)
        logger.info(f"   Order {idx}: {order_summary}")

    console.print(orders_table)

    # Template Variables Summary
    template_vars_table = Table(
        title="🔧 All Template Variables", box=box.ROUNDED, show_header=True
    )
    template_vars_table.add_column("Variable", style="cyan", width=30)
    template_vars_table.add_column("Type", style="yellow", width=20)
    template_vars_table.add_column("Value/Count", style="green")

    # Serialize context object to string for template
    context_str = ""
    if context:
        context_str = f"""RUNTIME CONTEXT (Loaded from Database):

CUSTOMER INFO:
  Name: {context.customer.name if context.customer else 'N/A'}
  ID: {context.customer.id if context.customer else 'N/A'}
  Type: {context.customer.type if context.customer else 'N/A'}
  Total Orders: {context.customer.total_orders_count if context.customer else 0}
  Last Order: {context.customer.last_order_date if context.customer else 'N/A'} - {context.customer.last_order_total if context.customer else 0} EGP

SALES CONTEXT:
  Available Products: {len(context.sales.available_products) if context.sales else 0}
  Active Promotions: {len(context.sales.active_promotions) if context.sales else 0}
  Product Categories: {len(context.sales.product_categories) if context.sales else 0}

CUSTOMER STATUS:
  Days Since Last Order: {context.customer_status.days_since_last_order if hasattr(context, 'customer_status') and context.customer_status else 'N/A'}
  Stock Level: {context.customer_status.calculated_stock_level if hasattr(context, 'customer_status') and context.customer_status else 0}%
  Customer Tier: {context.customer_status.customer_tier if hasattr(context, 'customer_status') and context.customer_status else 'N/A'}
  Is New Customer: {context.customer_status.is_new_customer if hasattr(context, 'customer_status') and context.customer_status else False}
"""
    else:
        context_str = "RUNTIME CONTEXT: None (Context not loaded)"

    # Extract promotions and products from context for template
    active_promotions = []
    product_catalog = []

    if context and context.sales:
        # Convert promotions to dicts for template
        active_promotions = [
            {
                "name": promo.name,
                "description": promo.description,
                "discount_percent": promo.discount_percent,
                "valid_until": promo.valid_until,
            }
            for promo in context.sales.active_promotions
        ]

        # Convert products to dicts for template
        product_catalog = [
            {
                "name": product.name,
                "category": product.category,
                "price": product.price,
                "unit": product.unit,
            }
            for product in context.sales.available_products
        ]

    template_variables = {
        "persona": config["persona"],
        "goal": config["goal"],
        "agent_mode": config.get("agent_mode", "hybrid_adaptive"),
        "proactive_settings": config.get("proactive_settings", {}),
        "instructions": config["instructions"],
        "context": context_str,  # Use serialized context string for template
        "steps": config["steps"],
        "tools": config["tools"],
        "sales_psychology": config.get("sales_psychology", {}),
        "workflow_logic": config.get("workflow_logic", ""),
        "customer_info": state.customer_info,
        "previous_orders": state.previous_orders,
        "conversation_history": state.messages,
        "stored_memories": state.memories,
        "proactive_suggestions_count": state.proactive_suggestions_count,
        "current_phase": current_phase,
        "active_promotions": active_promotions,  # Add promotions list
        "product_catalog": product_catalog,  # Add products list
    }

    logger.info("🔧 Template Variables Summary:")
    for var_name, var_value in template_variables.items():
        var_type = type(var_value).__name__

        if isinstance(var_value, (list, dict)):
            var_display = f"{len(var_value)} items"
        elif isinstance(var_value, str):
            var_display = f"{len(var_value)} chars"
        else:
            var_display = str(var_value)[:50]

        template_vars_table.add_row(var_name, var_type, var_display)
        logger.info(f"   - {var_name}: {var_type} = {var_display}")

    console.print(template_vars_table)
    console.print("=" * 100 + "\n")

    # Perform the rendering
    logger.info("🎨 Rendering template with Jinja2...")
    try:
        rendered = template.render(**template_variables)
        logger.info(f"✅ Template rendered successfully: {len(rendered)} characters")
    except Exception as e:
        logger.error(f"❌ Template rendering FAILED: {str(e)}")
        console.print(
            Panel(
                f"[bold red]ERROR:[/bold red] {str(e)}",
                title="❌ Template Rendering Error",
                border_style="red",
            )
        )
        raise

    # Log FULL rendered prompt
    console.print("\n" + "█" * 120)
    console.print("█" * 120)
    console.print(
        Panel.fit(
            "[bold green on black]✅✅✅ FULL RENDERED PROMPT - VERIFY CONTEXT ✅✅✅[/bold green on black]",
            border_style="bright_green",
            padding=(1, 3),
        )
    )
    console.print("█" * 120)
    console.print("█" * 120)

    # Display FULL rendered prompt (not just preview)
    console.print(
        Panel(
            f"[white]{rendered}[/white]",
            title=f"📄 FULL RENDERED PROMPT ({len(rendered)} characters)",
            border_style="green",
            expand=True,
        )
    )

    console.print("\n" + "█" * 120)
    console.print("█" * 120 + "\n")

    # COMPREHENSIVE Context Verification in rendered prompt
    console.print("\n" + "█" * 120)
    console.print(
        Panel.fit(
            "[bold yellow on black]🔍🔍🔍 CONTEXT VERIFICATION - CHECK ALL FIELDS 🔍🔍🔍[/bold yellow on black]",
            border_style="bright_yellow",
            padding=(1, 3),
        )
    )
    console.print("█" * 120 + "\n")

    logger.info("🔍 Verifying ALL context fields in rendered prompt...")

    verification_table = Table(
        title="✅ Context Fields Verification in Rendered Prompt",
        box=box.ROUNDED,
        show_header=True,
    )
    verification_table.add_column("Source", style="magenta", width=20)
    verification_table.add_column("Field", style="cyan", width=25)
    verification_table.add_column("Value", style="yellow", width=30)
    verification_table.add_column("Found?", style="green", width=15)

    verification_results = []

    # Check customer_info fields
    customer_name = state.customer_info.get("name", "")
    customer_tier = state.customer_info.get("tier", "")
    customer_type = state.customer_info.get("type", "")

    if customer_name:
        name_found = customer_name in rendered
        verification_table.add_row(
            "customer_info", "name", customer_name, "✅ YES" if name_found else "❌ NO"
        )
        verification_results.append(("customer_name", name_found))
        logger.info(f"   Name '{customer_name}' found: {name_found}")

    if customer_tier:
        tier_found = customer_tier in rendered
        verification_table.add_row(
            "customer_info", "tier", customer_tier, "✅ YES" if tier_found else "❌ NO"
        )
        verification_results.append(("customer_tier", tier_found))
        logger.info(f"   Tier '{customer_tier}' found: {tier_found}")

    if customer_type:
        type_found = customer_type in rendered
        verification_table.add_row(
            "customer_info", "type", customer_type, "✅ YES" if type_found else "❌ NO"
        )
        verification_results.append(("customer_type", type_found))
        logger.info(f"   Type '{customer_type}' found: {type_found}")

    # Check runtime context fields
    if context and context.customer:
        runtime_name = str(context.customer.name)
        runtime_found = runtime_name in rendered
        verification_table.add_row(
            "runtime.context",
            "customer.name",
            runtime_name[:30],
            "✅ YES" if runtime_found else "❌ NO",
        )
        verification_results.append(("runtime_customer_name", runtime_found))
        logger.info(f"   Runtime customer name '{runtime_name}' found: {runtime_found}")

    if context and hasattr(context, "customer_status") and context.customer_status:
        tier_value = str(context.customer_status.customer_tier)
        tier_context_found = tier_value in rendered
        verification_table.add_row(
            "runtime.context",
            "customer_status.tier",
            tier_value,
            "✅ YES" if tier_context_found else "❌ NO",
        )
        verification_results.append(("runtime_tier", tier_context_found))
        logger.info(f"   Runtime tier '{tier_value}' found: {tier_context_found}")

        days_since = str(context.customer_status.days_since_last_order)
        days_found = days_since in rendered
        verification_table.add_row(
            "runtime.context",
            "days_since_last_order",
            days_since,
            "✅ YES" if days_found else "❌ NO",
        )
        verification_results.append(("days_since_order", days_found))
        logger.info(f"   Days since last order '{days_since}' found: {days_found}")

    console.print(verification_table)

    # Summary statistics
    total_checks = len(verification_results)
    passed_checks = sum(1 for _, found in verification_results if found)

    summary_table = Table(
        title="📊 Verification Summary", box=box.ROUNDED, show_header=True
    )
    summary_table.add_column("Metric", style="cyan", width=30)
    summary_table.add_column("Value", style="yellow", width=20)

    summary_table.add_row("Total Checks", str(total_checks))
    summary_table.add_row("Passed Checks", f"[green]{passed_checks}[/green]")
    summary_table.add_row("Failed Checks", f"[red]{total_checks - passed_checks}[/red]")
    summary_table.add_row(
        "Success Rate",
        f"{(passed_checks/total_checks*100) if total_checks > 0 else 0:.1f}%",
    )
    summary_table.add_row(
        '"RUNTIME CONTEXT" mentions', str(rendered.count("RUNTIME CONTEXT"))
    )
    summary_table.add_row(
        '"customer" mentions', str(rendered.lower().count("customer"))
    )

    console.print(summary_table)

    if passed_checks == total_checks:
        console.print(
            "\n[bold green]✅ ALL CONTEXT FIELDS VERIFIED SUCCESSFULLY! ✅[/bold green]\n"
        )
    else:
        console.print(
            f"\n[bold red]⚠️ WARNING: {total_checks - passed_checks} context fields NOT found in prompt! ⚠️[/bold red]\n"
        )

    console.print("=" * 100 + "\n")
    logger.info("=" * 100 + "\n")

    return rendered
