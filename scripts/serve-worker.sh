#!/bin/bash
# LiveKit Worker Script
# Starts the LiveKit voice agent worker

set -e

echo "🎙️ Starting LiveKit Voice Agent Worker..."

# Check required environment variables
if [ -z "$LIVEKIT_URL" ]; then
    echo "⚠️  Warning: LIVEKIT_URL not set"
fi

if [ -z "$LIVEKIT_API_KEY" ]; then
    echo "⚠️  Warning: LIVEKIT_API_KEY not set"
fi

if [ -z "$LIVEKIT_API_SECRET" ]; then
    echo "⚠️  Warning: LIVEKIT_API_SECRET not set"
fi

echo "🔗 LiveKit URL: $LIVEKIT_URL"
echo ""

# Start the worker using uv (dev mode for auto-reload)
exec uv run python voice_agent_worker.py dev
