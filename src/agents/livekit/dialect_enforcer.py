"""Saudi (KSA) dialect enforcement for TTS."""

import logging
import re
from livekit.plugins import elevenlabs

logger = logging.getLogger(__name__)


def enforce_saudi_dialect(text: str) -> str:
    """
    Convert Egyptian/Levantine/MSA to Saudi (KSA) dialect.

    Args:
        text: Input text in any Arabic dialect

    Returns:
        Text converted to Saudi dialect
    """
    replacements = {
        # Pronunciation fixes for ElevenLabs TTS:
        # Note: "باقة" replaced with English "package" in prompts
        # Egyptian → Saudi:
        "ازيك": "كيفك",
        "عامل إيه": "كيف حالك",
        "إيه": "وش",
        "ليه": "ليش",
        "عايز": "تبي",
        "عايزة": "تبين",
        "عايز إيه": "وش تبي",
        "فين": "وين",
        "يا عم": "يا أخوي",
        "دلوقتي": "الحين",
        "كده": "كذا",
        "يا باشا": "يا أخوي",
        "يا فندم": "يا أستاذ",
        "حضرتك": "سيدي",
        "بتاع": "حق",
        "علشان": "عشان",
        # Levantine → Saudi:
        "شو": "وش",
        "هلق": "الحين",
        "هيك": "كذا",
        "منيح": "زين",
        "شو بدك": "وش تبي",
        # MSA → Saudi:
        "كيف حالك": "كيفك",
        "ماذا": "وش",
        "أين": "وين",
        "لماذا": "ليش",
        "أريد": "أبي",
        "أريد أن": "أبي",
        "سأقول": "بقول",
    }

    cleaned = text
    for wrong, correct in replacements.items():
        cleaned = cleaned.replace(wrong, correct)

    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


class SaudiElevenLabsTTS(elevenlabs.TTS):
    """ElevenLabs TTS with Saudi (KSA) dialect enforcement."""

    async def synthesize(self, text: str):
        """
        Synthesize speech with Saudi dialect enforcement.

        Args:
            text: Text to synthesize

        Returns:
            Synthesized audio
        """
        saudi_text = enforce_saudi_dialect(text)

        if text != saudi_text:
            logger.info(f"🔄 Fixed dialect: '{text}' → '{saudi_text}'")

        return await super().synthesize(saudi_text)
