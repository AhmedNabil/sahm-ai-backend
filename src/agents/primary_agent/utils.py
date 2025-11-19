"""Utility functions used in the voice agent graph."""

from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage


def load_chat_model(fully_specified_name: str) -> BaseChatModel:
    """Load a chat model from a fully specified name.

    Args:
        fully_specified_name (str): String in the format 'provider/model'.
    """
    provider, model = fully_specified_name.split("/", maxsplit=1)
    return init_chat_model(model, model_provider=provider)


def split_model_and_provider(fully_specified_name: str) -> dict:
    """Initialize the configured chat model."""
    if "/" in fully_specified_name:
        provider, model = fully_specified_name.split("/", maxsplit=1)
    else:
        provider = None
        model = fully_specified_name
    return {"model": model, "provider": provider}


def format_memories_for_prompt(memories) -> str:
    """Format memories for inclusion in the system prompt."""
    if not memories:
        return ""

    formatted = "\n".join(
        f"[{mem.key}]: {mem.value['content']} (Context: {mem.value['context']}) (Similarity: {mem.score:.2f})"
        for mem in memories
    )

    if formatted:
        return f"""
<memories>
The following are relevant memories about the user from previous conversations:
{formatted}
</memories>"""

    return ""


def clean_text_for_speech(text: str) -> str:
    """Clean text for better speech synthesis."""
    # Remove markdown formatting
    cleaned = text.replace("**", "")
    cleaned = cleaned.replace("*", "")
    cleaned = cleaned.replace("```", "")
    cleaned = cleaned.replace("`", "")

    # Remove excessive whitespace
    cleaned = " ".join(cleaned.split())

    return cleaned


__all__ = [
    "split_model_and_provider",
    "format_memories_for_prompt",
    "clean_text_for_speech",
]
