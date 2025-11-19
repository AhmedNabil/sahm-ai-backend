"""Errors package for custom exceptions and error handling.

This package provides a comprehensive hierarchy of custom exceptions
following best practices for error handling in Python applications.
"""

from .base import (
    AgentNotFoundError,
    BaseApplicationError,
    DatabaseConnectionError,
    DomainError,
    DuplicateEmailError,
    ErrorCategory,
    ExternalServiceError,
    InfrastructureError,
    InvalidConfigurationError,
    InvalidCredentialsError,
    InvalidTokenError,
    LLMServiceError,
    SecurityError,
    SessionNotFoundError,
    TaskExecutionError,
    TaskNotFoundError,
    TokenExpiredError,
    UnauthorizedAccessError,
    UserNotFoundError,
    ValidationError,
)

__all__ = [
    # Base classes
    "BaseApplicationError",
    "DomainError",
    "InfrastructureError",
    "ValidationError",
    "SecurityError",
    "ExternalServiceError",
    "ErrorCategory",
    # Domain errors
    "AgentNotFoundError",
    "TaskNotFoundError",
    "UserNotFoundError",
    "SessionNotFoundError",
    "TaskExecutionError",
    # Validation errors
    "InvalidConfigurationError",
    "DuplicateEmailError",
    # Security errors
    "UnauthorizedAccessError",
    "InvalidCredentialsError",
    "TokenExpiredError",
    "InvalidTokenError",
    # Infrastructure errors
    "DatabaseConnectionError",
    # External service errors
    "LLMServiceError",
]
