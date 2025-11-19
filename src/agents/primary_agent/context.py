"""Define the runtime context information for the primary agent."""

import os
from dataclasses import dataclass, field, fields
from typing import Optional
from typing_extensions import Annotated

from src.agents.primary_agent import prompts


@dataclass(kw_only=True)
class PrimaryContext:
    """Main context class for the primary agent memory graph system."""

    thread_id: Annotated[str, {"__template_metadata__": {"kind": "thread"}}] = field(
        default="default",
        metadata={
            "description": "The thread ID to use for the agent's interactions. "
            "This is used to group interactions together, allowing the agent to maintain context across multiple messages   "
            "in the same conversation. If not provided, a default thread ID will be used."
        },
    )

    # ============================================
    # LLM CONFIGURATION
    # ============================================
    system_prompt: str = field(
        default=prompts.SYSTEM_PROMPT,
        metadata={
            "description": "The system prompt to use for the agent's interactions. "
            "This prompt sets the context and behavior for the agent."
        },
    )
    model: Annotated[str, {"__template_metadata__": {"kind": "llm"}}] = field(
        default="openai/gpt-4o",
        metadata={
            "description": "The name of the language model to use for the agent's main interactions. "
            "Should be in the form: provider/model-name."
        },
    )
    temperature: float = field(
        default=0.3,
        metadata={
            "description": "LLM temperature (0.0-1.0). Lower = more focused, higher = more creative"
        },
    )

    max_tokens: int = field(
        default=500,
        metadata={"description": "Maximum tokens in LLM response"},
    )

    # ============================================
    # AGENT BEHAVIOR
    # ============================================

    max_turns: int = field(
        default=20,
        metadata={"description": "Maximum conversation turns before forcing end"},
    )

    enable_streaming: bool = field(
        default=True,
        metadata={
            "description": "Enable immediate streaming responses (critical for < 200ms latency!)"
        },
    )

    enable_caching: bool = field(
        default=True,
        metadata={"description": "Enable Redis caching for customer/product lookups"},
    )

    # ============================================
    # PERFORMANCE
    # ============================================

    timeout_seconds: float = 5.0
    """Maximum time for any single agent operation"""

    parallel_execution: bool = True
    """Enable parallel execution of independent API calls (2-3x speedup!)"""

    cache_ttl_seconds: int = 3600
    """Cache time-to-live (1 hour default)"""

    # ============================================
    # CUSTOMER CONTEXT (للمحادثة)
    # ============================================

    phone_number: str = ""
    """Customer phone number"""

    customer_id: str | None = None
    """Customer database ID"""

    customer_name: str | None = None
    """Customer name (Arabic)"""

    customer_type: str = "unknown"
    """Customer type: new, returning, unknown"""

    customer_segment: str = "regular"
    """Customer segment: VIP, premium, regular"""

    total_orders: int = 0
    """Total number of orders"""

    last_order_total: float = 0.0
    """Last order total amount (EGP)"""

    last_order_date: str | None = None
    """Last order date (ISO format)"""

    # ============================================
    # VOICE SERVICES
    # ============================================

    stt_model: str = "whisper-1"
    """Speech-to-text model (OpenAI Whisper)"""

    stt_language: str = "ar"
    """STT language code (Arabic)"""

    tts_model: str = "eleven_multilingual_v2"
    """Text-to-speech model (ElevenLabs)"""

    tts_voice_id: str = "ocqVw6LVSdCxCra4XhMH"
    """TTS voice ID (Rakin - Male Arabic voice)"""

    tts_stability: float = 0.5
    """TTS voice stability (0.0-1.0)"""

    tts_similarity_boost: float = 0.75
    """TTS similarity boost (0.0-1.0)"""

    # ============================================
    # DATABASE & EXTERNAL SERVICES
    # ============================================

    database_url: str | None = None
    """PostgreSQL database URL (uses env var if not set)"""

    redis_url: str | None = None
    """Redis URL (uses env var if not set)"""

    # ============================================
    # MONITORING & DEBUGGING
    # ============================================

    enable_metrics: bool = True
    """Enable Prometheus metrics collection"""

    log_level: str = "INFO"
    """Logging level: DEBUG, INFO, WARNING, ERROR"""

    track_latency: bool = True
    """Track per-agent latency in state.latency_breakdown"""

    # ============================================
    # BUSINESS RULES (DAIRY WHOLESALE)
    # ============================================

    min_order_amount: float = 100.0
    """Minimum order total (in EGP)"""

    default_delivery_days: int = 1
    """Default delivery timeframe (next day)"""

    vip_discount_threshold: float = 5000.0
    """Total order history to qualify as VIP customer (EGP)"""

    vip_discount_percentage: float = 5.0
    """VIP customer discount (%)"""

    # ============================================
    # PROMPTS & LANGUAGE
    # ============================================

    language: str = "ar"
    """Conversation language (Arabic)"""

    dialect: str = "egyptian"
    """Arabic dialect (Egyptian)"""

    greeting_template: str = field(
        default="أهلاً {name}! ازاي نقدر نساعدك النهاردة؟",
        metadata={"description": "Greeting message template"},
    )

    def __post_init__(self) -> None:
        """Fetch env vars for attributes that were not passed as args."""
        for f in fields(self):
            if not f.init:
                continue

            if getattr(self, f.name) == f.default:
                setattr(self, f.name, os.environ.get(f.name.upper(), f.default))
