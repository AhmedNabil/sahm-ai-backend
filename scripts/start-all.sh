#!/bin/bash
# Start All Services Script
# Runs migrations, API server, and LiveKit worker concurrently

set -e

echo "🚀 Starting all services..."
echo ""

# Run migrations first
./scripts/migrate.sh

echo ""
echo "📦 Starting services in parallel..."
echo ""

# Function to handle cleanup on exit
cleanup() {
    echo ""
    echo "🛑 Stopping all services..."
    kill 0
}

trap cleanup EXIT INT TERM

# Start API server in background
(
    echo "🌐 Starting API server..."
    ./scripts/serve-api.sh
) &
API_PID=$!

# Start LiveKit worker in background
(
    echo "🎙️ Starting LiveKit worker..."
    ./scripts/serve-worker.sh
) &
WORKER_PID=$!

echo ""
echo "✅ All services started!"
echo "   API Server PID: $API_PID"
echo "   Worker PID: $WORKER_PID"
echo ""
echo "Press Ctrl+C to stop all services"
echo ""

# Wait for all background processes
wait
