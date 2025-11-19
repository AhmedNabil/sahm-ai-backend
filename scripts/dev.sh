#!/bin/bash
# Development Script
# Runs API server in development mode with auto-reload

set -e

echo "🔧 Starting development server..."

# Set development environment
export RELOAD=true

# Run migrations first
./scripts/migrate.sh

echo ""

# Start API server with reload
./scripts/serve-api.sh
