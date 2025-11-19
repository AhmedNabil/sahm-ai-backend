"""Application-wide constants.

This module contains all constant values used throughout the application,
organized by domain and functionality for better maintainability.
"""

from pathlib import Path

# Application Constants
APP_NAME = "AI Agents Platform"
APP_VERSION = "1.0.0"
APP_DESCRIPTION = "A platform for managing AI agents with MongoDB integration"

# API Constants
API_V1_PREFIX = "/api/v1"
API_TITLE = "AI Agents API"
API_DESCRIPTION = "RESTful API for AI Agents Platform"

# Database Constants
DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100
MIN_PAGE_SIZE = 1

# MongoDB Constants
DEFAULT_CONNECTION_TIMEOUT = 10  # seconds
DEFAULT_SERVER_SELECTION_TIMEOUT = 5  # seconds
MAX_POOL_SIZE = 50
MIN_POOL_SIZE = 5

# File and Directory Constants
LOG_DIR = Path("logs")
CONFIG_DIR = Path("config")
DATA_DIR = Path("data")
TEMP_DIR = Path("tmp")

# Security Constants
DEFAULT_JWT_EXPIRATION = 3600  # 1 hour in seconds
PASSWORD_MIN_LENGTH = 8
MAX_LOGIN_ATTEMPTS = 5
ACCOUNT_LOCKOUT_DURATION = 300  # 5 minutes in seconds

# Rate Limiting Constants
DEFAULT_RATE_LIMIT = "100 per minute"
API_RATE_LIMIT = "1000 per hour"
AUTH_RATE_LIMIT = "10 per minute"

# Agent Constants
MAX_AGENT_NAME_LENGTH = 100
MAX_AGENT_DESCRIPTION_LENGTH = 500
DEFAULT_AGENT_TIMEOUT = 30  # seconds
MAX_CONCURRENT_AGENTS = 10

# LLM Constants
DEFAULT_LLM_TEMPERATURE = 0.2
DEFAULT_LLM_MAX_TOKENS = 1000
LLM_REQUEST_TIMEOUT = 60  # seconds

# Monitoring and Metrics Constants
METRICS_PREFIX = "ai_agents"
HEALTH_CHECK_INTERVAL = 30  # seconds
LOG_ROTATION_SIZE = "10MB"
LOG_RETENTION_DAYS = 30

# Cache Constants
DEFAULT_CACHE_TTL = 300  # 5 minutes
MAX_CACHE_SIZE = 1000
CACHE_KEY_PREFIX = "ai_agents"

# Message and Content Constants
MAX_MESSAGE_LENGTH = 10000
MAX_CONTEXT_LENGTH = 50000
TRUNCATE_THRESHOLD = 8000
