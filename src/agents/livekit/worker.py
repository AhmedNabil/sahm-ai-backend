#!/usr/bin/env python3
"""
LiveKit Voice Agent Worker

This script runs the LiveKit voice agent worker that listens for
room connections and manages voice agent sessions.

Usage:
    python -m src.agents.livekit.worker
    python voice_agent_worker.py

Environment Variables:
    LIVEKIT_URL: LiveKit server URL (ws://localhost:7880 or cloud URL)
    LIVEKIT_API_KEY: LiveKit API key
    LIVEKIT_API_SECRET: LiveKit API secret
    OPENAI_API_KEY: OpenAI API key for LLM
    DEEPGRAM_API_KEY: Deepgram API key for STT/TTS
"""

from livekit.agents import WorkerOptions, cli

from src.agents.livekit.agent import entrypoint, prewarm

if __name__ == "__main__":
    cli.run_app(
        WorkerOptions(
            entrypoint_fnc=entrypoint,
            prewarm_fnc=prewarm,
        )
    )
