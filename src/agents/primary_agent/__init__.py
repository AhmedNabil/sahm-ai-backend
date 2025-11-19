"""Jarvis Agent with Memory Integration.

This package provides a voice-enabled Jarvis agent that combines:
- Voice input/output using OpenAI Whisper and ElevenLabs
- Memory management using LangGraph Store
- ReAct agent pattern for tool execution
- Rich CLI interface for enhanced user experience
"""

from src.agents.primary_agent import graph

__all__ = ["graph"]
