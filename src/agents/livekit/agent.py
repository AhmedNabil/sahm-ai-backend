"""LiveKit Voice Agent Entry Point.

Main entrypoint for Al-Mara'i voice agent with LangGraph integration.
All LiveKit-specific logic is now in the livekit module.
"""

import logging
import os
from dotenv import load_dotenv

import langchain
from livekit.agents import (
    Agent,
    JobContext,
    JobProcess,
    RoomInputOptions,
    WorkerOptions,
    cli,
)
from livekit.plugins import silero, langchain

# Import LangGraph components
from src.agents.dairy_agent.graph import graph
from src.agents.dairy_agent.context import Context

# Import LiveKit module components (use relative imports to avoid circular import)
from .config_loader import load_prompt_config
from .customer_analyzer import analyze_customer_status
from .prompt_renderer import render_system_prompt
from .agent_factory import create_agent_session
from .opening_messages import generate_opening_message

# Import our custom adapter
from .adapter import LangGraphAdapter
from src.agents.test_scenarios import get_scenario

logger = logging.getLogger("almaraei-voice-agent")

load_dotenv()

# Set ElevenLabs API key
if not os.getenv("ELEVENLABS_API_KEY") and os.getenv("ELEVEN_API_KEY"):
    os.environ["ELEVENLABS_API_KEY"] = os.getenv("ELEVEN_API_KEY")


# ============= TEST SCENARIO CONFIGURATION =============
# Change this number (1-6) to test different scenarios
# Set to None to use the default hardcoded data below
TEST_SCENARIO_NUMBER = 2  # Change to 1, 2, 3, 4, 5, or 6 to test different scenarios
# Scenarios:
# 1: Outbound + Returning (Gold) - Proactive Reorder (18 days gap)
# 2: Outbound + New Customer (Bronze) - First Contact
# 3: Inbound + Returning (Silver) - Regular Reorder
# 4: Inbound + New Customer (Bronze) - First Inquiry
# 5: Outbound + VIP (Platinum) - Re-engagement (35 days gap)
# 6: Inbound + High Volume (Gold) - Business Expansion


def prewarm(proc: JobProcess):
    """Prewarm function to load models."""
    proc.userdata["vad"] = silero.VAD.load()
    logger.info("✅ VAD model preloaded")


async def entrypoint(ctx: JobContext):
    """Main entrypoint with YAML/Jinja2 prompt system."""
    logger.info(f"🚀 Starting Al-Mara'i agent for room: {ctx.room.name}")

    # ============= LOAD PROMPT SYSTEM =============
    prompt_config, prompt_template = load_prompt_config()

    # ============= LOAD TEST SCENARIO OR USE DEFAULT DATA =============
    if TEST_SCENARIO_NUMBER is not None:
        # Load test scenario
        logger.info(f"🧪 Loading TEST SCENARIO #{TEST_SCENARIO_NUMBER}")
        scenario = get_scenario(TEST_SCENARIO_NUMBER)

        customer_info = scenario["customer_info"]
        sales_context = scenario["sales_context"]
        call_type = scenario["call_type"]

        logger.info(f"📋 Scenario: {scenario['scenario_name']}")
        logger.info(f"📞 Call Type: {call_type.upper()}")
        logger.info(f"👤 Customer: {customer_info.name} ({customer_info.type})")
        logger.info(f"🎯 Expected: {scenario['expected_opening']}")
        logger.info(f"📝 Notes: {scenario['test_notes']}")
    else:
        # Use default hardcoded data (import from test_scenarios to avoid duplication)
        logger.info("📋 Using DEFAULT scenario (Scenario #1)")
        scenario = get_scenario(1)
        customer_info = scenario["customer_info"]
        sales_context = scenario["sales_context"]
        call_type = "outbound"

    # ============= PROACTIVE ANALYSIS =============
    customer_status = analyze_customer_status(customer_info)

    logger.info("📊 Customer Analysis:")
    logger.info(f"  - Days since last order: {customer_status.days_since_last_order}")
    logger.info(f"  - Stock level: {customer_status.calculated_stock_level}%")
    logger.info(f"  - Customer tier: {customer_status.customer_tier}")
    logger.info(f"  - Products loaded: {len(sales_context.available_products)}")
    logger.info(f"  - Promotions loaded: {len(sales_context.active_promotions)}")

    # ============= PRE-RENDER LOGGING =============
    logger.info("\n" + "=" * 100)
    logger.info("🎨 PREPARING TO RENDER SYSTEM PROMPT")
    logger.info("=" * 100)
    logger.info("📋 Input Data Summary:")
    logger.info(f"   Customer Name: {customer_info.name}")
    logger.info(f"   Customer Type: {customer_info.type}")
    logger.info(f"   Customer Tier: {customer_status.customer_tier}")
    logger.info(f"   Total Orders: {customer_info.total_orders_count}")
    logger.info(f"   Days Since Last Order: {customer_status.days_since_last_order}")
    logger.info(f"   Stock Level: {customer_status.calculated_stock_level}%")
    logger.info(f"   Products: {len(sales_context.available_products)}")
    logger.info(f"   Promotions: {len(sales_context.active_promotions)}")
    logger.info(f"   Call Type: {call_type}")
    logger.info("=" * 100)

    # ============= RENDER SYSTEM PROMPT =============
    logger.info("🎨 Calling render_system_prompt()...")
    system_prompt = render_system_prompt(
        config=prompt_config,
        template=prompt_template,
        customer_info=customer_info,
        sales_context=sales_context,
        customer_status=customer_status,
        conversation_history=[],
    )

    logger.info("\n" + "=" * 100)
    logger.info("✅ SYSTEM PROMPT RENDERED SUCCESSFULLY")
    logger.info("=" * 100)
    logger.info(f"📝 Prompt Length: {len(system_prompt)} characters")
    logger.info(f"📝 Prompt Lines: {system_prompt.count(chr(10))} lines")

    # Verify customer data in prompt
    logger.info("🔍 Final Verification:")
    logger.info(
        f"   Customer name in prompt: {'✅ YES' if customer_info.name in system_prompt else '❌ NO'}"
    )
    logger.info(
        f"   Customer tier in prompt: {'✅ YES' if customer_status.customer_tier in system_prompt else '❌ NO'}"
    )
    logger.info(
        f"   Stock level in prompt: {'✅ YES' if f'{customer_status.calculated_stock_level}%' in system_prompt else '❌ NO'}"
    )
    logger.info("=" * 100 + "\n")

    # ============= CREATE DAIRY AGENT CONTEXT =============
    dairy_context = Context(
        model="openai/gpt-4o",
        call_purpose=f"{call_type.capitalize()} call - {customer_status.proactive_message_type}",
        customer=customer_info,
        sales=sales_context,
        customer_status=customer_status,
        system_prompt=system_prompt,
    )

    # Create config with thread_id for conversation tracking
    graph_config = {
        "configurable": {
            "thread_id": f"almaraei_{ctx.room.name}",
        },
    }

    logger.info(f"📋 Context created with customer: {customer_info.name}")
    logger.info(f"📋 Config created with thread_id: almaraei_{ctx.room.name}")

    # ============= CREATE AGENT WITH LANGGRAPH (USING CUSTOM ADAPTER) =============
    llm_adapter = LangGraphAdapter(
        graph=graph,
        config=graph_config,
        context=dairy_context,  # Pass the context here!
    )

    agent = Agent(
        instructions="",  # Use the YAML-based prompt in system_prompt
        llm=llm_adapter,
    )

    # ============= CREATE SESSION =============
    session = create_agent_session(ctx.proc.userdata["vad"])

    await session.start(
        agent=agent,
        room=ctx.room,
        room_input_options=RoomInputOptions(),
    )

    # ============= TRIGGER LLM TO START CONVERSATION =============
    # LLM will handle opening from workflow Step 1
    # We send an empty instruction to trigger the first response
    await session.generate_reply(instructions="ابدأ المكالمة")

    logger.info(
        f"✅ Agent started with {call_type.upper()} call - "
        f"LLM will handle opening from workflow steps"
    )


if __name__ == "__main__":
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint, prewarm_fnc=prewarm))
