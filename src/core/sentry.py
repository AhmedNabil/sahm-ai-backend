"""Sentry integration for error tracking and monitoring.

Provides setup and configuration for Sentry error tracking
in production environments.

Note: This module requires sentry-sdk package to be installed.
Install with: uv add sentry-sdk[fastapi]
"""


try:
    import sentry_sdk
    from sentry_sdk.integrations.fastapi import FastApiIntegration
    from sentry_sdk.integrations.logging import LoggingIntegration
    from sentry_sdk.integrations.redis import RedisIntegration
    from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration

    SENTRY_AVAILABLE = True
except ImportError:
    SENTRY_AVAILABLE = False

from src.core.config import get_settings
from src.core.logging import get_logger

logger = get_logger(__name__)


def setup_sentry(app=None) -> None:
    """Initialize Sentry SDK for error tracking.

    Args:
        app: Optional FastAPI application instance

    Note:
        Requires SENTRY_DSN environment variable to be set.
        Only initializes in production/staging environments.
        Requires sentry-sdk package: uv add sentry-sdk[fastapi]
    """
    if not SENTRY_AVAILABLE:
        logger.warning(
            "sentry_not_available",
            message="sentry-sdk package not installed, error tracking disabled",
        )
        return

    settings = get_settings()

    # Get Sentry DSN from environment
    sentry_dsn: str | None = getattr(settings, "sentry_dsn", None)

    if not sentry_dsn:
        logger.warning(
            "sentry_not_configured",
            message="SENTRY_DSN not set, error tracking disabled",
        )
        return

    # Only enable in production/staging
    if settings.environment not in ["production", "staging"]:
        logger.info(
            "sentry_disabled_in_development",
            environment=settings.environment,
        )
        return

    try:
        # Configure Sentry SDK
        sentry_sdk.init(
            dsn=sentry_dsn,
            environment=settings.environment,
            # Performance monitoring
            traces_sample_rate=0.1,  # 10% of transactions
            profiles_sample_rate=0.1,  # 10% of transactions for profiling
            # Integrations
            integrations=[
                FastApiIntegration(transaction_style="endpoint"),
                SqlalchemyIntegration(),
                RedisIntegration(),
                LoggingIntegration(
                    level=None,  # Capture all logs
                    event_level=None,  # Don't create events from logs
                ),
            ],
            # Release tracking
            release=f"{settings.app_name}@{settings.app_version}",
            # Additional options
            attach_stacktrace=True,
            send_default_pii=False,  # Don't send personally identifiable information
            max_breadcrumbs=50,
            before_send=before_send_filter,
        )

        logger.info(
            "sentry_initialized",
            environment=settings.environment,
            release=f"{settings.app_name}@{settings.app_version}",
        )

    except Exception as e:
        logger.error("sentry_initialization_failed", error=str(e), exc_info=True)


def before_send_filter(event, hint):
    """Filter events before sending to Sentry.

    Args:
        event: Sentry event dictionary
        hint: Additional context about the event

    Returns:
        Modified event or None to drop the event
    """
    # Filter out health check errors
    if "request" in event and event["request"].get("url", "").endswith("/health"):
        return None

    # Filter out specific exception types
    if "exc_info" in hint:
        exc_type, exc_value, tb = hint["exc_info"]
        # Don't report cancelled tasks
        if exc_type.__name__ == "CancelledError":
            return None

    return event


def capture_exception(error: Exception, **extra_context) -> str | None:
    """Manually capture an exception and send to Sentry.

    Args:
        error: Exception to capture
        **extra_context: Additional context to attach

    Returns:
        Event ID if sent, None otherwise
    """
    try:
        with sentry_sdk.push_scope() as scope:
            # Add extra context
            for key, value in extra_context.items():
                scope.set_extra(key, value)

            # Capture exception
            event_id = sentry_sdk.capture_exception(error)
            logger.debug("exception_captured_to_sentry", event_id=event_id)
            return event_id

    except Exception as e:
        logger.error("sentry_capture_failed", error=str(e))
        return None


def capture_message(
    message: str, level: str = "info", **extra_context
) -> str | None:
    """Manually capture a message and send to Sentry.

    Args:
        message: Message to capture
        level: Severity level (debug, info, warning, error, fatal)
        **extra_context: Additional context to attach

    Returns:
        Event ID if sent, None otherwise
    """
    try:
        with sentry_sdk.push_scope() as scope:
            # Add extra context
            for key, value in extra_context.items():
                scope.set_extra(key, value)

            # Capture message
            event_id = sentry_sdk.capture_message(message, level=level)
            logger.debug("message_captured_to_sentry", event_id=event_id)
            return event_id

    except Exception as e:
        logger.error("sentry_message_capture_failed", error=str(e))
        return None


def set_user_context(user_id: str, email: str | None = None, **extra) -> None:
    """Set user context for Sentry events.

    Args:
        user_id: User ID
        email: User email (optional)
        **extra: Additional user attributes
    """
    try:
        sentry_sdk.set_user(
            {
                "id": user_id,
                "email": email,
                **extra,
            }
        )
    except Exception as e:
        logger.error("sentry_set_user_failed", error=str(e))


def set_context(name: str, context: dict) -> None:
    """Set custom context for Sentry events.

    Args:
        name: Context name
        context: Context data dictionary
    """
    try:
        sentry_sdk.set_context(name, context)
    except Exception as e:
        logger.error("sentry_set_context_failed", error=str(e), context_name=name)


def add_breadcrumb(
    message: str, category: str = "default", level: str = "info", **data
) -> None:
    """Add a breadcrumb for Sentry events.

    Args:
        message: Breadcrumb message
        category: Breadcrumb category
        level: Severity level
        **data: Additional data
    """
    try:
        sentry_sdk.add_breadcrumb(
            message=message,
            category=category,
            level=level,
            data=data,
        )
    except Exception as e:
        logger.error("sentry_add_breadcrumb_failed", error=str(e))
