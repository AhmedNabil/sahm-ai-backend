"""System prompt rendering with Jinja2 templates."""

import logging
from datetime import datetime
from src.agents.dairy_agent.context import CustomerInfo, SalesContext, CustomerStatus

# Rich console for beautiful logging
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box

logger = logging.getLogger(__name__)
console = Console()


def render_system_prompt(
    config: dict,
    template,
    customer_info: CustomerInfo,
    sales_context: SalesContext,
    customer_status: CustomerStatus,
    conversation_history: list = None,
) -> str:
    """
    Render the system prompt with all context.

    Args:
        config: YAML configuration dict
        template: Jinja2 template object
        customer_info: Customer information
        sales_context: Sales context with products and promotions
        customer_status: Customer status analysis
        conversation_history: Previous conversation messages

    Returns:
        Rendered system prompt string
    """
    logger.info("\n" + "=" * 100)
    logger.info("🎨 LIVEKIT PROMPT RENDERING - START")
    logger.info("=" * 100)

    console.print("\n" + "=" * 100)
    console.print(
        Panel.fit(
            "[bold cyan]🎨 LIVEKIT PROMPT RENDERING PROCESS[/bold cyan]",
            border_style="cyan",
        )
    )

    # ============= LOG CUSTOMER INFO =============
    customer_table = Table(
        title="👤 Customer Information (Input)", box=box.ROUNDED, show_header=True
    )
    customer_table.add_column("Field", style="cyan", width=25)
    customer_table.add_column("Value", style="yellow", width=40)
    customer_table.add_column("Type", style="magenta", width=15)

    logger.info("👤 Customer Information:")
    customer_dict = customer_info.__dict__
    for key, value in customer_dict.items():
        value_str = str(value)[:50] if value is not None else "None"
        customer_table.add_row(key, value_str, type(value).__name__)
        logger.info(f"   {key}: {value_str}")

    console.print(customer_table)

    # ============= LOG SALES CONTEXT =============
    sales_table = Table(
        title="🛒 Sales Context (Input)", box=box.ROUNDED, show_header=True
    )
    sales_table.add_column("Metric", style="cyan", width=30)
    sales_table.add_column("Count", style="yellow", width=15)
    sales_table.add_column("Details", style="green")

    logger.info("🛒 Sales Context:")
    product_count = (
        len(sales_context.available_products) if sales_context.available_products else 0
    )
    promo_count = (
        len(sales_context.active_promotions) if sales_context.active_promotions else 0
    )

    sales_table.add_row(
        "Available Products", str(product_count), f"{product_count} products loaded"
    )
    sales_table.add_row(
        "Active Promotions", str(promo_count), f"{promo_count} promotions active"
    )

    logger.info(f"   Products: {product_count}")
    logger.info(f"   Promotions: {promo_count}")

    console.print(sales_table)

    # ============= LOG CUSTOMER STATUS =============
    status_table = Table(
        title="📊 Customer Status (Proactive Intelligence)",
        box=box.ROUNDED,
        show_header=True,
    )
    status_table.add_column("Metric", style="cyan", width=30)
    status_table.add_column("Value", style="magenta")

    logger.info("📊 Customer Status:")
    status_dict = customer_status.__dict__
    for key, value in status_dict.items():
        value_str = str(value)[:50] if value is not None else "None"
        status_table.add_row(key, value_str)
        logger.info(f"   {key}: {value_str}")

    console.print(status_table)

    # Prepare context for template
    context_items = [
        f"العميل: {customer_info.name} - {customer_info.type}",
        f"الأوردرات السابقة: {customer_info.total_orders_count} طلبات",
        f"آخر طلب: {customer_info.last_order_date or 'لا يوجد'}",
        f"حالة المخزون المتوقع: {customer_status.calculated_stock_level}%",
        f"المنتجات المتاحة: {len(sales_context.available_products) if sales_context.available_products else 0} منتج",
        f"العروض النشطة: {len(sales_context.active_promotions) if sales_context.active_promotions else 0} عرض",
        f"الوقت: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
    ]

    logger.info("📝 Context Items (Arabic):")
    for idx, item in enumerate(context_items, 1):
        logger.info(f"   {idx}. {item}")

    # Safely extract orders, products, and promotions
    previous_orders = []
    if customer_info.orders:
        previous_orders = [
            order.__dict__ for order in customer_info.orders if order is not None
        ]
    logger.info(f"📦 Previous Orders Count: {len(previous_orders)}")

    product_catalog = []
    if sales_context.available_products:
        product_catalog = [
            p.__dict__ for p in sales_context.available_products if p is not None
        ]
    logger.info(f"📦 Product Catalog Count: {len(product_catalog)}")

    active_promotions = []
    if sales_context.active_promotions:
        active_promotions = [
            promo.__dict__
            for promo in sales_context.active_promotions
            if promo is not None
        ]
    logger.info(f"🎁 Active Promotions Count: {len(active_promotions)}")

    # ============= LOG TEMPLATE VARIABLES =============
    template_vars_table = Table(
        title="🔧 Template Variables Summary", box=box.ROUNDED, show_header=True
    )
    template_vars_table.add_column("Variable", style="cyan", width=30)
    template_vars_table.add_column("Type", style="yellow", width=20)
    template_vars_table.add_column("Value/Count", style="green")

    template_variables = {
        "persona": config.get("persona", ""),
        "goal": config.get("goal", ""),
        "agent_mode": config.get("agent_mode", "hybrid_adaptive"),
        "proactive_settings": config.get("proactive_settings", {}),
        "instructions": config.get("instructions", []),
        "context": context_items,
        "steps": config.get("steps", []),
        "tools": config.get("tools", []),
        "sales_psychology": config.get("sales_psychology", {}),
        "workflow_logic": config.get("workflow_logic", ""),
        "customer_info": customer_info.__dict__,
        "previous_orders": previous_orders,
        "product_catalog": product_catalog,
        "active_promotions": active_promotions,
        "conversation_history": conversation_history or [],
        "customer_status": customer_status.__dict__,
        "days_since_last_order": customer_status.days_since_last_order,
        "calculated_stock_level": customer_status.calculated_stock_level,
        "customer_tier": customer_status.customer_tier,
    }

    logger.info("🔧 Template Variables:")
    for var_name, var_value in template_variables.items():
        var_type = type(var_value).__name__

        if isinstance(var_value, list):
            var_display = f"{len(var_value)} items"
        elif isinstance(var_value, dict):
            var_display = f"{len(var_value)} keys"
        elif isinstance(var_value, str):
            var_display = (
                f"{len(var_value)} chars" if len(var_value) > 50 else var_value[:50]
            )
        else:
            var_display = str(var_value)[:50]

        template_vars_table.add_row(var_name, var_type, var_display)
        logger.info(f"   {var_name}: {var_type} = {var_display}")

    console.print(template_vars_table)

    # ============= RENDER TEMPLATE =============
    logger.info("🎨 Starting Jinja2 template rendering...")
    console.print(
        Panel(
            f"[yellow]Template: {template.name}[/yellow]\n"
            f"[yellow]Template Path: {template.filename}[/yellow]",
            title="📄 Template Info",
            border_style="yellow",
        )
    )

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

    # ============= VERIFY CUSTOMER INFO IN PROMPT =============
    console.print("\n" + "=" * 100)
    console.print(
        Panel.fit(
            "[bold green]✅ PROMPT RENDERING COMPLETE - VERIFICATION[/bold green]",
            border_style="green",
        )
    )

    verification_table = Table(
        title="✅ Customer Data Verification in Rendered Prompt",
        box=box.ROUNDED,
        show_header=True,
    )
    verification_table.add_column("Field", style="cyan", width=25)
    verification_table.add_column("Value", style="yellow", width=30)
    verification_table.add_column("Found?", style="green", width=15)

    logger.info("🔍 Verifying customer data in rendered prompt:")

    # Verify customer name
    name_found = customer_info.name in rendered
    verification_table.add_row(
        "Customer Name", customer_info.name, "✅ YES" if name_found else "❌ NO"
    )
    logger.info(f"   Name '{customer_info.name}': {name_found}")

    # Verify customer tier
    tier_found = customer_status.customer_tier in rendered
    verification_table.add_row(
        "Customer Tier",
        customer_status.customer_tier,
        "✅ YES" if tier_found else "❌ NO",
    )
    logger.info(f"   Tier '{customer_status.customer_tier}': {tier_found}")

    # Verify stock level
    stock_str = f"{customer_status.calculated_stock_level}%"
    stock_found = stock_str in rendered
    verification_table.add_row(
        "Stock Level", stock_str, "✅ YES" if stock_found else "❌ NO"
    )
    logger.info(f"   Stock '{stock_str}': {stock_found}")

    console.print(verification_table)

    # ============= SHOW PROMPT PREVIEW =============
    prompt_preview = rendered[:800] if len(rendered) > 800 else rendered
    console.print(
        Panel(
            f"[white]{prompt_preview}...[/white]",
            title="📄 Rendered Prompt Preview (First 800 chars)",
            border_style="green",
            expand=False,
        )
    )

    # ============= STATISTICS =============
    stats_table = Table(title="📊 Prompt Statistics", box=box.ROUNDED, show_header=True)
    stats_table.add_column("Metric", style="cyan", width=30)
    stats_table.add_column("Value", style="yellow")

    stats_table.add_row("Total Characters", str(len(rendered)))
    stats_table.add_row("Total Lines", str(rendered.count("\n")))
    stats_table.add_row("'customer' mentions", str(rendered.lower().count("customer")))
    stats_table.add_row("'العميل' mentions (Arabic)", str(rendered.count("العميل")))
    stats_table.add_row("'order' mentions", str(rendered.lower().count("order")))

    logger.info("📊 Prompt Statistics:")
    logger.info(f"   Total Characters: {len(rendered)}")
    logger.info(f"   Total Lines: {rendered.count(chr(10))}")
    logger.info(f"   'customer' mentions: {rendered.lower().count('customer')}")
    logger.info(f"   'العميل' mentions: {rendered.count('العميل')}")

    console.print(stats_table)
    console.print("=" * 100 + "\n")
    logger.info("=" * 100 + "\n")

    return rendered
