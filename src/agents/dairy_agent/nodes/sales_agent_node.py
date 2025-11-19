"""Sales agent node - Main conversational agent with proactive capabilities."""

import logging
from typing import Dict, List
from langchain_openai import ChatOpenAI
from langchain_core.messages import AIMessage
from langgraph.runtime import Runtime
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import box
from rich.syntax import Syntax
import json

from src.agents.dairy_agent.state import AgentState
from src.agents.dairy_agent.context import Context
from src.agents.dairy_agent.utils import (
    load_config_and_template,
    render_system_prompt,
    log_context_info,
    detect_phase,
)
from src.agents.dairy_agent.tools import create_order

logger = logging.getLogger(__name__)
console = Console()


def sales_agent_node(
    state: AgentState, runtime: Runtime[Context]
) -> Dict[str, List[AIMessage]]:
    """Main sales agent node with proactive capabilities"""

    config, template = load_config_and_template()

    context = runtime.context

    # Log context info
    log_context_info(context)

    # Detect conversation phase
    current_phase = detect_phase(state)

    # Render prompt with current state
    system_prompt = render_system_prompt(state, config, template, context)

    # Rich Console Logging
    console.print("\n")
    console.rule(
        "[bold magenta]🧠 SALES AGENT NODE - LLM INVOCATION[/bold magenta]",
        style="magenta",
    )
    console.print()

    # Context Panel
    context_info = f"""[bold cyan]Phase:[/bold cyan] {current_phase}
[bold cyan]Total Messages:[/bold cyan] {len(state.messages)}
[bold cyan]Model:[/bold cyan] GPT-4o
[bold cyan]Temperature:[/bold cyan] 0.7"""

    console.print(
        Panel(
            context_info,
            title="[bold yellow]📊 Conversation Context[/bold yellow]",
            border_style="yellow",
        )
    )
    console.print()

    # Tools Panel
    tools_table = Table(
        title="🔧 Available Tools",
        box=box.ROUNDED,
        border_style="cyan",
        show_header=True,
        header_style="bold cyan",
    )
    tools_table.add_column("#", style="dim", width=3)
    tools_table.add_column("Tool Name", style="yellow", width=20)
    tools_table.add_column("Description", style="white", width=50)

    tools_table.add_row(
        "1",
        "create_order",
        "Create order in external CRM system (POST to crm.cds-connect.online)",
    )

    console.print(tools_table)
    console.print()

    console.print("[bold yellow]⏳ Invoking LLM with tools...[/bold yellow]")
    console.print()

    # Call LLM with create_order tool
    llm = ChatOpenAI(model="gpt-4o", temperature=0.7).bind_tools(tools=[create_order])
    messages = [{"role": "system", "content": system_prompt}, *state.messages]

    response = llm.invoke(messages)

    # Response Analysis
    console.print(
        Panel(
            f"[bold green]Response Type:[/bold green] {type(response).__name__}\n"
            f"[bold green]Has Content:[/bold green] {bool(response.content)}\n"
            f"[bold green]Content Length:[/bold green] {len(response.content) if response.content else 0} chars",
            title="[bold green]📥 LLM Response Received[/bold green]",
            border_style="green",
        )
    )
    console.print()

    if response.content:
        content_preview = (
            response.content[:300] + "..."
            if len(response.content) > 300
            else response.content
        )
        console.print(
            Panel(
                f"[white]{content_preview}[/white]",
                title="[bold cyan]💬 Response Content Preview[/bold cyan]",
                border_style="cyan",
            )
        )
        console.print()

    # Handle tool calls
    if hasattr(response, "tool_calls") and response.tool_calls:
        console.print(
            Panel(
                f"[bold yellow]🎯 LLM DECIDED TO USE TOOLS![/bold yellow]\n\n"
                f"[bold white]Number of Tool Calls:[/bold white] {len(response.tool_calls)}",
                title="[bold yellow]🔧 Tool Usage Detected[/bold yellow]",
                border_style="yellow",
                box=box.DOUBLE,
            )
        )
        console.print()

        # Tool Calls Details Table
        tool_calls_table = Table(
            title="📋 Tool Calls Details",
            box=box.ROUNDED,
            border_style="magenta",
            show_header=True,
            header_style="bold magenta",
        )
        tool_calls_table.add_column("#", style="dim", width=3)
        tool_calls_table.add_column("Tool Name", style="yellow", width=20)
        tool_calls_table.add_column("Tool ID", style="cyan", width=30)
        tool_calls_table.add_column("Arguments", style="white", width=50)

        for idx, tool_call in enumerate(response.tool_calls, 1):
            tool_name = tool_call.get("name", "N/A")
            tool_id = tool_call.get("id", "N/A")
            args = tool_call.get("args", {})
            args_preview = (
                json.dumps(args, indent=2, ensure_ascii=False)[:100] + "..."
                if len(json.dumps(args)) > 100
                else json.dumps(args, indent=2, ensure_ascii=False)
            )

            tool_calls_table.add_row(str(idx), tool_name, tool_id, args_preview)

        console.print(tool_calls_table)
        console.print()

        console.print("[bold green]✅ Returning tool calls for execution[/bold green]")
        console.rule(
            "[bold green]✅ Node Complete - Tools Pending[/bold green]", style="green"
        )
        console.print("\n")

        # Return the full AIMessage with tool_calls, not a plain dict
        return {
            "messages": [response],  # Return the AIMessage object directly
            "pending_tool_calls": response.tool_calls,
        }

    # No tool calls
    console.print(
        Panel(
            "[bold blue]📝 LLM responded with text only (no tool calls)[/bold blue]\n\n"
            "[white]The agent provided a conversational response without invoking any tools.[/white]",
            title="[bold blue]💬 Text Response Only[/bold blue]",
            border_style="blue",
        )
    )
    console.print()

    console.print("[bold green]✅ sales_agent_node completed successfully[/bold green]")
    console.rule("[bold green]✅ Node Complete[/bold green]", style="green")
    console.print("\n")

    # Return the AIMessage object directly, not a plain dict
    return {
        "messages": [response],
    }
