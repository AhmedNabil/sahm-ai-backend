"""Input sanitization and validation utilities."""

import re
from typing import Any

from src.core.logging import logger


def sanitize_string(value: Any) -> str:
    """Sanitize a string value by stripping whitespace and ensuring string type.

    Args:
        value: Value to sanitize

    Returns:
        str: Sanitized string

    Raises:
        ValueError: If value cannot be converted to string
    """
    if value is None:
        return ""

    try:
        sanitized = str(value).strip()
        return sanitized
    except Exception as e:
        logger.error("string_sanitization_failed", value=value, error=str(e))
        raise ValueError(f"Cannot sanitize value: {e}")


def sanitize_email(email: str) -> str:
    """Sanitize and validate an email address.

    Args:
        email: Email address to sanitize

    Returns:
        str: Sanitized lowercase email

    Raises:
        ValueError: If email format is invalid
    """
    sanitized = sanitize_string(email).lower()

    # Basic email validation regex
    email_pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"

    if not re.match(email_pattern, sanitized):
        logger.warning("invalid_email_format", email=sanitized)
        raise ValueError("Invalid email format")

    return sanitized


def validate_password_strength(password: str) -> None:
    """Validate password strength requirements.

    Args:
        password: Password to validate

    Raises:
        ValueError: If password doesn't meet requirements
    """
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters long")

    if " " in password:
        raise ValueError("Password must not contain spaces")

    if not re.search(r"[A-Z]", password):
        raise ValueError("Password must contain at least one uppercase letter")

    if not re.search(r"[a-z]", password):
        raise ValueError("Password must contain at least one lowercase letter")

    if not re.search(r"\d", password):
        raise ValueError("Password must contain at least one digit")

    if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
        raise ValueError("Password must contain at least one special character")

    logger.debug("password_validation_passed")
