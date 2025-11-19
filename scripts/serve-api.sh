#!/bin/bash
# API Server Script
# Starts the FastAPI server using uvicorn

set -e

echo "🚀 Starting FastAPI server..."

# Default values
HOST="${HOST:-0.0.0.0}"
PORT="${PORT:-8000}"
WORKERS="${WORKERS:-1}"
RELOAD="${RELOAD:-false}"

# Build uvicorn command args
ARGS="--host $HOST --port $PORT"

if [ "$RELOAD" = "true" ]; then
    ARGS="$ARGS --reload"
fi

if [ "$WORKERS" != "1" ]; then
    ARGS="$ARGS --workers $WORKERS"
fi

echo "📡 Server will run on http://$HOST:$PORT"
echo "Command: uv run uvicorn src.main:app $ARGS"
echo ""

# Start the server using uv
exec uv run uvicorn src.main:app $ARGS
