#!/bin/bash
# Database Migration Script
# Runs Alembic migrations to update database schema

set -e

echo "🔄 Running database migrations..."

# Run Alembic migrations using uv
uv run alembic upgrade head

echo "✅ Database migrations completed successfully!"
