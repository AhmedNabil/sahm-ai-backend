"""Tool executor node - Executes pending tool calls."""

import logging
from typing import Dict, Any
from rich.console import Console
from rich.panel import Panel
from rich import box
from langchain_core.messages import ToolMessage

from src.agents.dairy_agent.state import AgentState
from src.agents.dairy_agent.tools import create_order

logger = logging.getLogger(__name__)
console = Console()

# Map tool names to actual tool functions
TOOL_MAP = {
    "create_order": create_order,
}


async def execute_tools(state: AgentState) -> Dict[str, Any]:
    """Execute pending tool calls and add results to messages"""

    console.print("\n")
    console.rule("[bold cyan]🔧 TOOL EXECUTOR NODE[/bold cyan]", style="cyan")
    console.print()

    if not state.pending_tool_calls:
        console.print(
            Panel(
                "[bold yellow]⚠️ No pending tool calls to execute[/bold yellow]",
                title="[bold yellow]⚠️ Warning[/bold yellow]",
                border_style="yellow",
            )
        )
        console.print()
        return {"pending_tool_calls": []}

    console.print(
        Panel(
            f"[bold white]Number of Tools to Execute:[/bold white] {len(state.pending_tool_calls)}",
            title="[bold cyan]📋 Tool Execution Queue[/bold cyan]",
            border_style="cyan",
        )
    )
    console.print()

    tool_messages = []

    for idx, tool_call in enumerate(state.pending_tool_calls, 1):
        tool_name = tool_call.get("name", "unknown")
        tool_id = tool_call.get("id", "unknown")
        tool_args = tool_call.get("args", {})

        console.print(
            f"[bold yellow]🔧 Executing Tool {idx}/{len(state.pending_tool_calls)}:[/bold yellow] [cyan]{tool_name}[/cyan]"
        )
        console.print(f"[dim]Tool ID: {tool_id}[/dim]")
        console.print()

        try:
            # Get the tool function
            tool_func = TOOL_MAP.get(tool_name)

            if not tool_func:
                error_msg = f"Tool '{tool_name}' not found in TOOL_MAP"
                logger.error(f"❌ {error_msg}")

                console.print(
                    Panel(
                        f"[bold red]Error:[/bold red] {error_msg}\n\n"
                        f"[white]Available tools: {list(TOOL_MAP.keys())}[/white]",
                        title="[bold red]❌ Tool Not Found[/bold red]",
                        border_style="red",
                    )
                )
                console.print()

                tool_messages.append(
                    ToolMessage(
                        content=error_msg,
                        tool_call_id=tool_id,
                        name=tool_name,
                    )
                )
                continue

            # Execute the tool (it's async)
            logger.info(f"🔧 Invoking {tool_name} with args: {tool_args}")
            result = await tool_func.ainvoke(tool_args)

            logger.info(f"✅ Tool {tool_name} executed successfully")

            # Create tool message with result
            tool_messages.append(
                ToolMessage(
                    content=str(result),
                    tool_call_id=tool_id,
                    name=tool_name,
                )
            )

        except Exception as e:
            error_msg = f"Error executing tool '{tool_name}': {str(e)}"
            logger.error(f"❌ {error_msg}", exc_info=True)

            console.print(
                Panel(
                    f"[bold red]Exception:[/bold red] {type(e).__name__}\n"
                    f"[bold red]Message:[/bold red] {str(e)}\n"
                    f"[bold red]Tool:[/bold red] {tool_name}",
                    title="[bold red]💥 Tool Execution Failed[/bold red]",
                    border_style="red",
                    box=box.DOUBLE,
                )
            )
            console.print()

            tool_messages.append(
                ToolMessage(
                    content=error_msg,
                    tool_call_id=tool_id,
                    name=tool_name,
                )
            )

    console.print(
        Panel(
            f"[bold green]✅ All tools executed[/bold green]\n\n"
            f"[white]Tool messages added: {len(tool_messages)}[/white]",
            title="[bold green]✅ Execution Complete[/bold green]",
            border_style="green",
        )
    )
    console.rule("[bold green]✅ Tool Executor Complete[/bold green]", style="green")
    console.print("\n")

    # Return updated state: add tool messages and clear pending_tool_calls
    return {
        "messages": tool_messages,
        "pending_tool_calls": [],  # Clear the pending calls
    }
