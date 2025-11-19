# Jarvis Agent

A sophisticated AI assistant inspired by Iron Man's JARVIS, with advanced voice capabilities and persistent memory. Built using LangGraph, OpenAI, and ElevenLabs, this agent combines professional efficiency with personable interaction, providing a comprehensive voice interaction experience with persistent memory.

## Features

- 🎙️ **Voice Input/Output**: Record voice commands and receive spoken responses
- 🧠 **Persistent Memory**: Remember user information across conversations using LangGraph Store
- 💬 **Rich CLI Interface**: Beautiful console interface with Rich library
- 🔧 **Flexible Configuration**: Easy setup via environment variables
- 🏗️ **Clean Architecture**: Follows domain-driven design principles
- 🧪 **Comprehensive Testing**: Full test suite included
- 🤖 **JARVIS Personality**: Professional yet personable, proactive assistance

## Architecture

The Jarvis agent follows a modular pipeline:

1. **Voice Input** → Audio recording from microphone
2. **Transcription** → OpenAI Whisper converts audio to text
3. **Memory Retrieval** → Relevant memories are fetched from store
4. **LangGraph Processing** → ReAct agent processes request with memory context
5. **Memory Storage** → Important information is saved for future use
6. **Response Generation** → Natural language response is created
7. **Voice Output** → ElevenLabs converts text to speech

## Project Structure

```
core/agents/jarvis_agent/
├── __init__.py          # Package initialization
├── main.py              # CLI interface and main agent class
├── graph.py             # LangGraph workflow definition
├── state.py             # State management
├── context.py           # Runtime context
├── prompts.py           # System prompts
├── tools.py             # Memory management tools
├── audio.py             # Voice input/output processing
└── utils.py             # Utility functions
```

## Getting Started

### Prerequisites

1. **Python Dependencies**: Install via Poetry:

   ```bash
   poetry install
   ```

2. **API Keys**: Add to your `.env` file:

   ```env
   OPENAI_API_KEY="your-openai-api-key"
   ELEVENLABS_API_KEY="your-elevenlabs-api-key"
   ```

3. **Audio System**: Ensure your system has microphone access

### Quick Start

1. **Run with Voice**:

   ```bash
   poetry run jarvis
   ```

2. **Run Text-Only Mode**:

   ```bash
   poetry run jarvis --no-voice
   ```

3. **Custom User ID**:
   ```bash
   poetry run jarvis --user-id alice
   ```

## Usage Examples

### Voice Mode

1. Start the agent: `poetry run jarvis`
2. Wait for the recording prompt
3. Speak your message (e.g., "Hello, my name is Alice and I love cooking")
4. Press Enter to stop recording
5. The agent will process your request and respond with voice

### Text Mode

1. Start the agent: `poetry run jarvis --no-voice`
2. Type your message when prompted
3. The agent will respond with text

### Example Conversations

**Memory Storage:**

- "Hi, I'm Bob and I work as a software engineer. Please remember this."
- "I love Italian food, especially pizza. Don't forget!"

**Memory Retrieval:**

- "What do you remember about me?"
- "What are my food preferences?"

**Memory Updates:**

- "Actually, I prefer Thai food over Italian food now."

## Configuration

### Environment Variables

```env
# Required
OPENAI_API_KEY="your-openai-api-key"
ELEVENLABS_API_KEY="your-elevenlabs-api-key"

# Optional Voice Settings
VOICE_ENABLED=true
DEFAULT_VOICE_ID="pNInz6obpgDQGcFmaJgB"  # ElevenLabs voice ID
DEFAULT_SAMPLE_RATE=16000

# Model Configuration
MODEL="openai/gpt-4o-mini"  # Default model
```

### Voice IDs

Popular ElevenLabs voice IDs:

- `pNInz6obpgDQGcFmaJgB` - Adam (default)
- `EXAVITQu4vr4xnSDxMaL` - Sarah
- `VR6AewLTigWG4xSOukaG` - Arnold

## Memory Management

The agent automatically manages memories by:

1. **Extracting Important Information**: Names, preferences, facts, goals
2. **Storing with Context**: Each memory includes content and conversational context
3. **Smart Retrieval**: Relevant memories are surfaced based on conversation
4. **Memory Updates**: Conflicting information triggers memory updates

### Memory Tools

- `upsert_memory`: Store or update user information
- `search_memories`: Find relevant stored information
- `list_all_memories`: View all stored memories for debugging

## Integration with Your Project

### As a Module

```python
from jarvis_agent import JarvisAgent

# Initialize agent
agent = JarvisAgent(
    user_id="alice",
    voice_enabled=True,
    voice_id="pNInz6obpgDQGcFmaJgB"
)

# Process text input
response = await agent.process_text_input("Hello, how are you?")

# Get stored memories
memories = agent.get_memories()
```

### In Your FastAPI App

```python
from fastapi import FastAPI
from jarvis_agent.main import JarvisAgent

app = FastAPI()
agent = JarvisAgent(voice_enabled=False)  # Text-only for API

@app.post("/chat")
async def chat(message: str, user_id: str):
    agent.user_id = user_id
    response = await agent.process_text_input(message)
    return {"response": response}
```

## Testing

Run the test suite:

```bash
# Run all tests
poetry run pytest tests/test_jarvis_agent.py -v

# Run specific test
poetry run pytest tests/test_jarvis_agent.py::TestJarvisAgent::test_memory_storage -v
```

## Troubleshooting

### Common Issues

1. **Audio Not Working**:

   - Check microphone permissions
   - Verify `sounddevice` installation
   - Test with `--no-voice` flag

2. **ElevenLabs Errors**:

   - Verify API key is correct
   - Check account credits
   - Ensure voice ID exists

3. **Memory Not Persisting**:
   - Currently uses InMemoryStore (resets on restart)
   - For persistence, configure PostgreSQL store

### Debug Mode

Enable debug logging:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## Advanced Usage

### Custom Tools

Add your own tools to the agent:

```python
from langchain_core.tools import tool

@tool
async def custom_tool(query: str) -> str:
    """Your custom tool description."""
    return f"Processed: {query}"

# Add to tools.py get_voice_tools() function
```

### Custom Memory Store

Use PostgreSQL for persistent memory:

```python
from langgraph.store.postgres import PostgresStore

store = PostgresStore(connection_string="postgresql://...")
agent.store = store
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all tests pass
5. Submit a pull request

## License

This project follows the same license as the main repository.

## Acknowledgments

- [LangChain Memory Agent](https://github.com/langchain-ai/memory-agent) - Memory management patterns
- [Voice File Agent](https://github.com/von-development/voice-file-agent) - Voice I/O implementation
- [LangGraph](https://github.com/langchain-ai/langgraph) - Graph-based workflow framework
- [ElevenLabs](https://elevenlabs.io/) - Text-to-speech API
- [OpenAI](https://openai.com/) - Speech-to-text and language models
