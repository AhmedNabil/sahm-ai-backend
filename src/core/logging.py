"""Logging configuration and setup for the application.

This module provides structured logging configuration using structlog with Rich console support,
with environment-specific formatters and handlers. It supports both console-friendly development
logging with beautiful Rich formatting and JSON-formatted production logging for log aggregation.
"""

import json
import logging
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import structlog

from src.core.config import Environment, LogFormat, settings

# Ensure log directory exists
settings.log_dir.mkdir(parents=True, exist_ok=True)


def get_log_file_path() -> Path:
    """Get the current log file path based on date and environment.

    Returns:
        Path: The path to the log file (JSONL format)
    """
    env_prefix = settings.environment.value
    date_str = datetime.now(UTC).strftime("%Y-%m-%d")
    return settings.log_dir / f"{env_prefix}-{date_str}.jsonl"


class JsonlFileHandler(logging.Handler):
    """Custom handler for writing structured JSONL logs to daily rotating files.

    This handler writes one JSON object per line, making it easy to parse
    and ingest into log aggregation systems like ELK, Loki, or CloudWatch.
    """

    def __init__(self, file_path: Path) -> None:
        """Initialize the JSONL file handler.

        Args:
            file_path: Path to the log file where entries will be written
        """
        super().__init__()
        self.file_path = file_path

    def emit(self, record: logging.LogRecord) -> None:
        """Emit a log record to the JSONL file.

        Args:
            record: The log record to write
        """
        try:
            # Build structured log entry
            log_entry: dict[str, Any] = {
                "timestamp": datetime.fromtimestamp(record.created, tz=UTC).isoformat(),
                "level": record.levelname,
                "logger": record.name,
                "message": record.getMessage(),
                "module": record.module,
                "function": record.funcName,
                "pathname": record.pathname,
                "lineno": record.lineno,
                "environment": settings.environment.value,
            }

            # Add exception info if present
            if record.exc_info:
                log_entry["exc_info"] = self.format(record)

            # Add extra fields from structlog if they exist
            if hasattr(record, "extra") and isinstance(record.extra, dict):
                log_entry.update(record.extra)

            # Write as single line JSON
            with open(self.file_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(log_entry, default=str) + "\n")

        except Exception:
            self.handleError(record)

    def close(self) -> None:
        """Close the handler."""
        super().close()


def get_structlog_processors(use_rich: bool = False) -> list[Any]:
    """Get the structlog processor chain based on configuration.

    Args:
        use_rich: Whether to use Rich console rendering

    Returns:
        List of structlog processors configured for the environment
    """
    # Common processors for all environments
    processors: list[Any] = [
        # Add log level to event dict
        structlog.stdlib.add_log_level,
        # Add logger name
        structlog.stdlib.add_logger_name,
        # Add timestamp
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        # Stack info renderer
        structlog.processors.StackInfoRenderer(),
        # Format exception info
        structlog.processors.format_exc_info,
        # Handle positional args
        structlog.stdlib.PositionalArgumentsFormatter(),
        # Decode unicode
        structlog.processors.UnicodeDecoder(),
    ]

    # Add callsite info only in test environment (too verbose for development)
    if settings.environment == Environment.TEST:
        processors.append(
            structlog.processors.CallsiteParameterAdder(
                {
                    structlog.processors.CallsiteParameter.FILENAME,
                    structlog.processors.CallsiteParameter.FUNC_NAME,
                    structlog.processors.CallsiteParameter.LINENO,
                }
            )
        )

    # Add environment context to all logs
    processors.append(
        structlog.processors.dict_tracebacks,
    )

    # Choose renderer based on format
    if settings.log_format == LogFormat.CONSOLE:
        # Console renderer for development
        # Use colors=False for cleaner output in VS Code terminal
        processors.append(
            structlog.dev.ConsoleRenderer(
                colors=False,  # Disable colors for cleaner output
                exception_formatter=structlog.dev.RichTracebackFormatter(
                    show_locals=settings.environment == Environment.DEVELOPMENT
                ),
            )
        )
    else:
        # JSON renderer for production
        processors.append(structlog.processors.JSONRenderer())

    return processors


def configure_logging() -> None:
    """Configure structured logging for the application.

    Sets up structlog with appropriate processors and handlers based on
    the environment configuration. Uses Rich for beautiful console output
    in development, and structured JSON logs for production.
    """
    # Convert LogLevel enum to logging level
    log_level = getattr(logging, settings.log_level.value, logging.INFO)

    # Create handlers list
    handlers: list[logging.Handler] = []

    # Add file handler for production/staging environments
    if settings.environment in (Environment.PRODUCTION, Environment.STAGING):
        log_file_path = get_log_file_path()
        file_handler = JsonlFileHandler(log_file_path)
        file_handler.setLevel(log_level)
        handlers.append(file_handler)

    # Add console handler - using standard StreamHandler only
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    handlers.append(console_handler)

    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        level=log_level,
        handlers=handlers,
        force=True,  # Override any existing configuration
    )

    # Silence noisy third-party loggers
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)

    # Configure structlog
    structlog.configure(
        processors=get_structlog_processors(
            use_rich=False
        ),  # Always use False - ConsoleRenderer handles colors
        wrapper_class=structlog.stdlib.BoundLogger,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )


# Configure logging on module import
configure_logging()


def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    """Get a structured logger instance.

    Args:
        name: Optional logger name for identification. If not provided,
              uses the caller's module name.

    Returns:
        A configured structlog BoundLogger instance

    Example:
        >>> logger = get_logger(__name__)
        >>> logger.info("user_logged_in", user_id=123, email="user@example.com")
    """
    return structlog.get_logger(name)


# Create module-level logger
logger = get_logger(__name__)

# Log initialization (simplified)
logger.info(
    "logging_configured",
    env=settings.environment.value,
    level=settings.log_level.value,
)
