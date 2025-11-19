"""Agent session factory for creating LiveKit agent sessions."""

import logging
import os
from livekit.agents import AgentSession
from livekit.plugins import openai, silero
from livekit.plugins import elevenlabs
from livekit.plugins.turn_detector.multilingual import MultilingualModel

from .dialect_enforcer import SaudiElevenLabsTTS

logger = logging.getLogger(__name__)


def create_agent_session(vad_model) -> AgentSession:
    """
    Create and configure a LiveKit AgentSession.

    Args:
        vad_model: Voice Activity Detection model (from silero.VAD.load())

    Returns:
        Configured AgentSession instance
    """
    session = AgentSession(
        vad=vad_model,
        stt=openai.STT(
            model="whisper-1",
            language="ar",
            prompt="محمود، مندوب مبيعات، المراعي، حليب، عصير، زبادي، جبنة، عرض، خصم، كرتونة، طلب، أوردر، خمسة عشر، عشرين، ريال، package",
        ),
        tts=SaudiElevenLabsTTS(
            voice_id=os.getenv("ELEVENLABS_VOICE_ID", "gFqEbrURNHZpUOmMsx2f"),
            model="eleven_turbo_v2_5",
            voice_settings=elevenlabs.VoiceSettings(
                stability=0.85,
                similarity_boost=0.6,
                style=0.1,
                use_speaker_boost=False,
                speed=1.2,
            ),
            # ===== NEW CONFIG (Testing for smooth pricing phrases) =====
            streaming_latency=4,  # Max latency optimization (0-4, 4 is fastest)
            auto_mode=True,  # Enable auto_mode for sentence-level chunking (smoother for pricing phrases)
            apply_text_normalization="on",  # "on" makes % pronounce correctly in Arabic
            # chunk_length_schedule removed - auto_mode handles chunking at sentence boundaries
            # This prevents mid-phrase pauses like "خمستاشر" [pause] "جنيه"
            # ===== OLD CONFIG (Uncomment to revert if issues) =====
            # streaming_latency=3,
            # auto_mode=False,  # Disable to prevent choppy speech - will use word chunking instead of sentence
            # apply_text_normalization="on",  # "on" makes % pronounce correctly in Arabic
            # chunk_length_schedule=[
            #     180,
            #     220,
            #     280,
            #     350,
            # ],  # Larger chunks for smoother speech flow - prevents pausing at commas
            language="ar",
        ),
        turn_detection=MultilingualModel(),
    )

    logger.info("✅ AgentSession created with Saudi TTS and Arabic STT")
    return session
