"""Create order tool for dairy agent - calls external CRM API."""

import logging
from typing import Any
from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field
import httpx
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import box
from rich.text import Text

logger = logging.getLogger(__name__)
console = Console()

# CRM API Configuration
CRM_API_BASE_URL = "https://crm.cds-connect.online"
CRM_API_TIMEOUT = 30.0


class CreateOrderInput(BaseModel):
    """Input schema for create_order tool."""

    client_name: str = Field(
        description="Customer's name in Arabic (e.g., 'أحمد', 'محمد')"
    )
    company_name: str = Field(
        description="Company or shop name (e.g., 'سوبر ماركت الأمل', 'محل النور')"
    )
    contact_email: str = Field(
        description="Customer's email address for order confirmation"
    )
    order_details: list[dict[str, Any]] = Field(
        description="List of order items, each with keys: id (SKU), name (product name), amount (price), quantity"
    )


async def _create_order_impl(
    client_name: str,
    company_name: str,
    contact_email: str,
    order_details: list[dict[str, Any]],
) -> str:
    """Create a new order in the external CRM system.

    Use this tool when the customer confirms they want to place an order.
    Each order item should include: id (SKU), name (product name), amount (price), and quantity.

    Args:
        client_name: Customer's name (e.g., "أحمد", "محمد")
        company_name: Company or shop name (e.g., "سوبر ماركت الأمل", "محل النور")
        contact_email: Customer's email address for order confirmation
        order_details: List of order items, each with keys: id, name, amount, quantity
            Example: [{"id": "sku-1", "name": "لبن كامل الدسم", "amount": 120, "quantity": 2}]

    Returns:
        Success or error message in Arabic for the customer
    """
    # Header
    console.print("\n")
    console.rule("[bold cyan]🤖 LLM TOOL INVOCATION[/bold cyan]", style="cyan")
    console.print()

    # Tool Info Panel
    tool_info = f"""[bold yellow]Tool:[/bold yellow] create_order
[bold yellow]Invoked By:[/bold yellow] LLM (GPT-4o)
[bold yellow]Purpose:[/bold yellow] Create order in external CRM system
[bold yellow]API Endpoint:[/bold yellow] {CRM_API_BASE_URL}/api/orders"""

    console.print(
        Panel(
            tool_info,
            title="[bold magenta]🔧 Tool Information[/bold magenta]",
            border_style="magenta",
            box=box.DOUBLE,
        )
    )
    console.print()

    try:
        # Customer Info Panel
        customer_info = f"""[bold green]Client Name:[/bold green] {client_name}
[bold green]Company:[/bold green] {company_name}
[bold green]Email:[/bold green] {contact_email}
[bold green]Total Items:[/bold green] {len(order_details)}"""

        console.print(
            Panel(
                customer_info,
                title="[bold blue]👤 Customer Information[/bold blue]",
                border_style="blue",
            )
        )
        console.print()

        # Order Items Table
        table = Table(
            title="📦 Order Items Details",
            box=box.ROUNDED,
            border_style="cyan",
            show_header=True,
            header_style="bold cyan",
        )
        table.add_column("#", style="dim", width=3)
        table.add_column("Product Name", style="yellow", width=30)
        table.add_column("SKU", style="magenta", width=15)
        table.add_column("Price", justify="right", style="green", width=12)
        table.add_column("Qty", justify="center", style="cyan", width=6)
        table.add_column("Subtotal", justify="right", style="bold green", width=12)

        total_items = 0
        total_amount = 0.0

        for idx, item in enumerate(order_details, 1):
            name = item.get("name", "N/A")
            sku = item.get("id", "N/A")
            price = item.get("amount", 0)
            quantity = item.get("quantity", 0)
            subtotal = price * quantity

            total_items += quantity
            total_amount += subtotal

            table.add_row(
                str(idx),
                name,
                sku,
                f"{price:.2f} EGP",
                str(quantity),
                f"{subtotal:.2f} EGP",
            )

        console.print(table)
        console.print()

        # Order Summary Panel
        summary = f"""[bold cyan]Total Items:[/bold cyan] {total_items} units
[bold cyan]Total Amount:[/bold cyan] [bold green]{total_amount:.2f} EGP[/bold green]"""

        console.print(
            Panel(
                summary,
                title="[bold yellow]💰 Order Summary[/bold yellow]",
                border_style="yellow",
            )
        )
        console.print()

        # Prepare the payload
        payload = {
            "client_name": client_name,
            "company_name": company_name,
            "contact_email": contact_email,
            "order_details": order_details,
        }

        # API Request Info
        request_info = f"""[bold white]Method:[/bold white] POST
[bold white]URL:[/bold white] {CRM_API_BASE_URL}/api/orders
[bold white]Timeout:[/bold white] {CRM_API_TIMEOUT}s
[bold white]Headers:[/bold white] Content-Type: application/json
[bold white]Payload:[/bold white] 
{payload}"""

        console.print(
            Panel(
                request_info,
                title="[bold cyan]📤 API Request Details[/bold cyan]",
                border_style="cyan",
            )
        )
        console.print()

        console.print("[bold yellow]⏳ Sending request to CRM API...[/bold yellow]")
        console.print()

        # Make API call to CRM
        async with httpx.AsyncClient(timeout=CRM_API_TIMEOUT) as client:
            response = await client.post(
                f"{CRM_API_BASE_URL}/api/orders",
                json=payload,
                headers={"Content-Type": "application/json"},
            )

            # Response Panel
            response_headers_table = Table(
                title="Response Headers",
                box=box.SIMPLE,
                show_header=False,
                border_style="dim",
            )
            for key, value in response.headers.items():
                response_headers_table.add_row(
                    f"[cyan]{key}[/cyan]", f"[white]{value}[/white]"
                )

            console.print(
                Panel(
                    f"[bold green]Status Code:[/bold green] {response.status_code}\n",
                    title="[bold green]📥 API Response Received[/bold green]",
                    border_style="green",
                )
            )
            console.print(response_headers_table)
            console.print()

            response.raise_for_status()

            result = response.json()

            # Success Panel
            success_msg = f"""[bold green]✅ ORDER CREATED SUCCESSFULLY![/bold green]

[bold white]CRM Response:[/bold white]
{result}

[bold cyan]Client:[/bold cyan] {client_name}
[bold cyan]Company:[/bold cyan] {company_name}
[bold cyan]Total:[/bold cyan] [bold green]{total_amount:.2f} EGP[/bold green]"""

            console.print(
                Panel(
                    success_msg,
                    title="[bold green]🎉 Success[/bold green]",
                    border_style="green",
                    box=box.DOUBLE,
                )
            )
            console.print()
            console.rule(
                "[bold green]✅ Tool Execution Complete[/bold green]", style="green"
            )
            console.print("\n")

            # Return success message in Arabic
            return f"""✅ تم تأكيد الطلب بنجاح يا باشا!

📋 **بيانات الطلب:**
👤 العميل: {client_name}
🏢 المحل: {company_name}
📧 البريد: {contact_email}

📦 **تفاصيل الطلب:**
عدد الأصناف: {len(order_details)} صنف
إجمالي الكميات: {total_items} وحدة
المبلغ الإجمالي: {total_amount:.2f} جنيه

🚚 هيتم التوصيل في خلال 24 ساعة إن شاء الله.
شكراً لتعاملك معانا! 🙏"""

    except httpx.HTTPStatusError as e:
        console.print()
        error_details = f"""[bold red]Status Code:[/bold red] {e.response.status_code}
[bold red]Response:[/bold red] {e.response.text}
[bold red]URL:[/bold red] {e.request.url}
[bold red]Method:[/bold red] {e.request.method}

[bold yellow]Request Headers:[/bold yellow]
{dict(e.request.headers)}"""

        console.print(
            Panel(
                error_details,
                title="[bold red]❌ HTTP ERROR[/bold red]",
                border_style="red",
                box=box.DOUBLE,
            )
        )
        console.print()
        console.rule("[bold red]❌ Tool Execution Failed[/bold red]", style="red")
        console.print("\n")

        logger.error(
            f"CRM API HTTP Error: {e.response.status_code} - {e.response.text}"
        )
        return f"عذراً يا فندم، حصل مشكلة في تسجيل الطلب. الرجاء المحاولة مرة تانية أو التواصل مع الدعم الفني."

    except httpx.TimeoutException as e:
        console.print()
        timeout_details = f"""[bold red]Timeout Duration:[/bold red] {CRM_API_TIMEOUT}s
[bold red]Endpoint:[/bold red] {CRM_API_BASE_URL}/api/orders
[bold red]Error:[/bold red] {str(e)}

[bold yellow]The CRM API did not respond within the timeout period.[/bold yellow]"""

        console.print(
            Panel(
                timeout_details,
                title="[bold red]⏱️ TIMEOUT ERROR[/bold red]",
                border_style="red",
                box=box.DOUBLE,
            )
        )
        console.print()
        console.rule("[bold red]❌ Tool Execution Failed[/bold red]", style="red")
        console.print("\n")

        logger.error(f"CRM API Timeout after {CRM_API_TIMEOUT}s")
        return "عذراً يا فندم، النظام بطيء شوية دلوقتي. ممكن تجرب تاني بعد شوية؟"

    except Exception as e:
        console.print()
        error_details = f"""[bold red]Error Type:[/bold red] {type(e).__name__}
[bold red]Error Message:[/bold red] {str(e)}
[bold red]Client:[/bold red] {client_name}
[bold red]Company:[/bold red] {company_name}

[bold yellow]This is an unexpected error. Check the stack trace in logs.[/bold yellow]"""

        console.print(
            Panel(
                error_details,
                title="[bold red]💥 UNEXPECTED ERROR[/bold red]",
                border_style="red",
                box=box.DOUBLE,
            )
        )
        console.print()
        console.rule("[bold red]❌ Tool Execution Failed[/bold red]", style="red")
        console.print("\n")

        logger.error(f"Unexpected error in create_order: {str(e)}", exc_info=True)
        return f"حصل خطأ غير متوقع: {str(e)}. الرجاء التواصل مع الدعم الفني."


# Create the StructuredTool
create_order = StructuredTool.from_function(
    coroutine=_create_order_impl,
    name="create_order",
    description="""Create a new order in the external CRM system.

Use this tool when the customer confirms they want to place an order.
Each order item should include: id (SKU), name (product name), amount (price), and quantity.

Example order_details:
[{"id": "sku-1", "name": "لبن كامل الدسم", "amount": 120, "quantity": 2}]
""",
    args_schema=CreateOrderInput,
)
