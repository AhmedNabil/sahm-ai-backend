"""Streaming utilities for real-time TTS responses.

This module provides helpers for streaming text-to-speech audio
while agent processing is happening in parallel.
"""

import asyncio
from typing import Any

from ..core.logging import get_logger

logger = get_logger(__name__)


class StreamingHelper:
    """Advanced streaming helper with TTS integration.

    Provides immediate audio responses while parallel API calls execute,
    implementing the pattern described in LangGraph-Parallel-Architecture.md

    Example:
        >>> async def agent_with_streaming(state, helper):
        ...     # Immediate acknowledgment
        ...     await helper.stream("تمام، خليني أشوف...")
        ...
        ...     # Parallel API calls while user hears the response
        ...     async with asyncio.TaskGroup() as group:
        ...         t1 = group.create_task(db.query())
        ...         t2 = group.create_task(api.call())
        ...
        ...     # Continue with results
        ...     await helper.stream("لقيت بياناتك!")
    """

    def __init__(
        self,
        output_queue: asyncio.Queue | None = None,
        tts_engine: Any | None = None,
        enable_tts: bool = True,
    ):
        """Initialize streaming helper.

        Args:
            output_queue: Queue for streaming output
            tts_engine: Text-to-speech engine (optional)
            enable_tts: Whether to enable TTS conversion
        """
        self.output_queue = output_queue or asyncio.Queue()
        self.tts_engine = tts_engine
        self.enable_tts = enable_tts
        self.is_streaming = False
        self.stream_count = 0

    async def stream(self, text: str, priority: str = "normal") -> None:
        """Stream text immediately to user.

        The text will be:
        1. Converted to speech (if TTS enabled)
        2. Sent to output queue immediately
        3. Played while other processing continues

        Args:
            text: Arabic text to stream
            priority: Priority level ("high", "normal", "low")

        Example:
            >>> await helper.stream("أهلاً بيك!")
            >>> # User hears this immediately
            >>>
            >>> # Continue processing while audio plays
            >>> data = await expensive_operation()
        """
        if not text or not text.strip():
            logger.warning("empty_stream_text")
            return

        self.stream_count += 1
        self.is_streaming = True

        logger.info(
            "streaming_text",
            text=text[:50],
            length=len(text),
            priority=priority,
            count=self.stream_count,
        )

        # Prepare message
        message = {
            "type": "text",
            "content": text,
            "priority": priority,
            "sequence": self.stream_count,
        }

        # Convert to audio if TTS enabled
        if self.enable_tts and self.tts_engine:
            try:
                audio_data = await self._text_to_speech(text)
                message["audio"] = audio_data
                message["type"] = "audio"
            except Exception as e:
                logger.error("tts_conversion_failed", error=str(e))
                # Fall back to text-only

        # Send to queue
        await self.output_queue.put(message)

    async def stream_audio(
        self, audio_data: bytes, format: str = "pcm16", sample_rate: int = 24000
    ) -> None:
        """Stream pre-generated audio directly.

        Args:
            audio_data: Raw audio bytes
            format: Audio format ("pcm16", "mp3", etc.)
            sample_rate: Sample rate in Hz
        """
        if not audio_data:
            logger.warning("empty_audio_data")
            return

        self.stream_count += 1
        self.is_streaming = True

        logger.info(
            "streaming_audio",
            size=len(audio_data),
            format=format,
            sample_rate=sample_rate,
        )

        await self.output_queue.put(
            {
                "type": "audio",
                "content": audio_data,
                "format": format,
                "sample_rate": sample_rate,
                "sequence": self.stream_count,
            }
        )

    async def stream_filler(self, duration_ms: int = 500) -> None:
        """Stream a filler phrase while waiting.

        Useful for keeping the conversation natural during long waits.

        Args:
            duration_ms: How long to wait before filler

        Example:
            >>> # Start parallel tasks
            >>> async with asyncio.TaskGroup() as group:
            ...     task = group.create_task(slow_api_call())
            ...
            ...     # Stream filler while waiting
            ...     await helper.stream_filler(500)
            ...
            ... result = await task
        """
        await asyncio.sleep(duration_ms / 1000)

        fillers = [
            "لحظة واحدة...",
            "خلني أشوف...",
            "تمام، استنى شوية...",
            "جاري البحث...",
        ]

        import random

        filler = random.choice(fillers)
        await self.stream(filler, priority="low")

    async def stream_thinking(self) -> None:
        """Stream a thinking indicator."""
        await self.stream("🤔 بفكر...", priority="low")

    async def stream_success(self, message: str) -> None:
        """Stream a success message with high priority."""
        await self.stream(f"✅ {message}", priority="high")

    async def stream_error(self, message: str) -> None:
        """Stream an error message with high priority."""
        await self.stream(f"❌ {message}", priority="high")

    async def end_stream(self) -> None:
        """Signal end of streaming session."""
        logger.info("ending_stream", total_messages=self.stream_count)

        await self.output_queue.put({"type": "end", "sequence": self.stream_count})

        self.is_streaming = False
        self.stream_count = 0

    def get_queue(self) -> asyncio.Queue:
        """Get the output queue for consumers."""
        return self.output_queue

    async def _text_to_speech(self, text: str) -> bytes:
        """Convert text to speech using configured TTS engine.

        Args:
            text: Text to convert

        Returns:
            Audio bytes
        """
        if not self.tts_engine:
            raise RuntimeError("TTS engine not configured")

        # Call TTS engine (implementation depends on engine)
        # This is a placeholder - implement based on your TTS provider
        logger.debug("converting_to_speech", text=text[:50])

        if hasattr(self.tts_engine, "synthesize"):
            audio = await self.tts_engine.synthesize(text)
        elif hasattr(self.tts_engine, "convert"):
            audio = await self.tts_engine.convert(text)
        else:
            raise NotImplementedError("TTS engine must have synthesize() or convert()")

        return audio


class StreamConsumer:
    """Consumer for processing streamed output.

    Example:
        >>> consumer = StreamConsumer(audio_output_device)
        >>> await consumer.start(helper.get_queue())
    """

    def __init__(self, output_handler: Any):
        """Initialize consumer.

        Args:
            output_handler: Handler for audio output (e.g., speaker, file)
        """
        self.output_handler = output_handler
        self.is_running = False

    async def start(self, queue: asyncio.Queue) -> None:
        """Start consuming from queue.

        Args:
            queue: Queue to consume from
        """
        self.is_running = True
        logger.info("stream_consumer_started")

        try:
            while self.is_running:
                message = await queue.get()

                if message["type"] == "end":
                    logger.info("stream_consumer_received_end")
                    break

                await self._process_message(message)

        except Exception as e:
            logger.error("stream_consumer_error", error=str(e))
            raise
        finally:
            self.is_running = False
            logger.info("stream_consumer_stopped")

    async def stop(self) -> None:
        """Stop consuming."""
        self.is_running = False

    async def _process_message(self, message: dict[str, Any]) -> None:
        """Process a single message.

        Args:
            message: Message from queue
        """
        msg_type = message.get("type")

        if msg_type == "audio":
            await self._play_audio(message["content"])
        elif msg_type == "text":
            await self._display_text(message["content"])
        else:
            logger.warning("unknown_message_type", type=msg_type)

    async def _play_audio(self, audio_data: bytes) -> None:
        """Play audio through output handler."""
        if hasattr(self.output_handler, "play"):
            await self.output_handler.play(audio_data)
        else:
            logger.warning("output_handler_cannot_play_audio")

    async def _display_text(self, text: str) -> None:
        """Display text through output handler."""
        if hasattr(self.output_handler, "display"):
            await self.output_handler.display(text)
        else:
            logger.info("stream_text", text=text)


__all__ = ["StreamingHelper", "StreamConsumer"]
