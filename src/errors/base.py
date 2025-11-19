"""Base exception classes for the application.

This module provides a hierarchy of custom exceptions that follow best practices
for error handling and provide meaningful error messages with proper categorization.
"""

from abc import ABC
from enum import Enum
from typing import Any


class ErrorCategory(Enum):
    """Categories of errors for better error handling and logging."""

    DOMAIN = "domain"
    INFRASTRUCTURE = "infrastructure"
    APPLICATION = "application"
    VALIDATION = "validation"
    EXTERNAL = "external"
    SECURITY = "security"


class BaseApplicationError(Exception, ABC):
    """Base exception class for all application-specific errors.

    This class provides a consistent interface for all custom exceptions
    and includes metadata for better error tracking and debugging.
    """

    def __init__(
        self,
        message: str,
        category: ErrorCategory,
        error_code: str | None = None,
        details: dict[str, Any] | None = None,
        cause: Exception | None = None,
    ) -> None:
        """Initialize the base application error.

        Args:
            message: Human-readable error message
            category: Error category for classification
            error_code: Unique error code for this error type
            details: Additional error details as key-value pairs
            cause: The underlying exception that caused this error
        """
        super().__init__(message)
        self.message = message
        self.category = category
        self.error_code = error_code or self.__class__.__name__
        self.details = details or {}
        self.cause = cause

    def to_dict(self) -> dict[str, Any]:
        """Convert the exception to a dictionary for serialization.

        Returns:
            Dictionary representation of the exception
        """
        return {
            "error_type": self.__class__.__name__,
            "message": self.message,
            "category": self.category.value,
            "error_code": self.error_code,
            "details": self.details,
            "cause": str(self.cause) if self.cause else None,
        }


class DomainError(BaseApplicationError):
    """Base class for domain-specific business logic errors."""

    def __init__(
        self,
        message: str,
        error_code: str | None = None,
        details: dict[str, Any] | None = None,
        cause: Exception | None = None,
    ) -> None:
        super().__init__(
            message=message,
            category=ErrorCategory.DOMAIN,
            error_code=error_code,
            details=details,
            cause=cause,
        )


class InfrastructureError(BaseApplicationError):
    """Base class for infrastructure-related errors (database, external services)."""

    def __init__(
        self,
        message: str,
        error_code: str | None = None,
        details: dict[str, Any] | None = None,
        cause: Exception | None = None,
    ) -> None:
        super().__init__(
            message=message,
            category=ErrorCategory.INFRASTRUCTURE,
            error_code=error_code,
            details=details,
            cause=cause,
        )


class ValidationError(BaseApplicationError):
    """Base class for validation errors."""

    def __init__(
        self,
        message: str,
        field: str | None = None,
        value: Any | None = None,
        error_code: str | None = None,
        details: dict[str, Any] | None = None,
        cause: Exception | None = None,
    ) -> None:
        details = details or {}
        if field:
            details["field"] = field
        if value is not None:
            details["value"] = str(value)

        super().__init__(
            message=message,
            category=ErrorCategory.VALIDATION,
            error_code=error_code,
            details=details,
            cause=cause,
        )


class SecurityError(BaseApplicationError):
    """Base class for security-related errors."""

    def __init__(
        self,
        message: str,
        error_code: str | None = None,
        details: dict[str, Any] | None = None,
        cause: Exception | None = None,
    ) -> None:
        super().__init__(
            message=message,
            category=ErrorCategory.SECURITY,
            error_code=error_code,
            details=details,
            cause=cause,
        )


class ExternalServiceError(BaseApplicationError):
    """Base class for external service integration errors."""

    def __init__(
        self,
        message: str,
        service_name: str | None = None,
        error_code: str | None = None,
        details: dict[str, Any] | None = None,
        cause: Exception | None = None,
    ) -> None:
        details = details or {}
        if service_name:
            details["service_name"] = service_name

        super().__init__(
            message=message,
            category=ErrorCategory.EXTERNAL,
            error_code=error_code,
            details=details,
            cause=cause,
        )


# Specific domain errors
class AgentNotFoundError(DomainError):
    """Raised when a requested agent cannot be found."""

    def __init__(self, agent_id: str) -> None:
        super().__init__(
            message=f"Agent with ID '{agent_id}' not found",
            error_code="AGENT_NOT_FOUND",
            details={"agent_id": agent_id},
        )


class InvalidConfigurationError(ValidationError):
    """Raised when configuration is invalid."""

    def __init__(self, config_key: str, reason: str) -> None:
        super().__init__(
            message=f"Invalid configuration for '{config_key}': {reason}",
            field=config_key,
            error_code="INVALID_CONFIGURATION",
        )


class DatabaseConnectionError(InfrastructureError):
    """Raised when database connection fails."""

    def __init__(self, database_type: str, reason: str) -> None:
        super().__init__(
            message=f"Failed to connect to {database_type} database: {reason}",
            error_code="DATABASE_CONNECTION_FAILED",
            details={"database_type": database_type, "reason": reason},
        )


class UnauthorizedAccessError(SecurityError):
    """Raised when unauthorized access is attempted."""

    def __init__(self, resource: str, user_id: str | None = None) -> None:
        details = {"resource": resource}
        if user_id:
            details["user_id"] = user_id

        super().__init__(
            message=f"Unauthorized access to resource: {resource}",
            error_code="UNAUTHORIZED_ACCESS",
            details=details,
        )


class TaskNotFoundError(DomainError):
    """Raised when a requested task cannot be found."""

    def __init__(self, task_id: str) -> None:
        super().__init__(
            message=f"Task with ID '{task_id}' not found",
            error_code="TASK_NOT_FOUND",
            details={"task_id": task_id},
        )


class UserNotFoundError(DomainError):
    """Raised when a requested user cannot be found."""

    def __init__(self, user_id: str | None = None, email: str | None = None) -> None:
        if email:
            message = f"User with email '{email}' not found"
            details = {"email": email}
        else:
            message = f"User with ID '{user_id}' not found"
            details = {"user_id": user_id}

        super().__init__(
            message=message,
            error_code="USER_NOT_FOUND",
            details=details,
        )


class SessionNotFoundError(DomainError):
    """Raised when a requested session cannot be found."""

    def __init__(self, session_id: str) -> None:
        super().__init__(
            message=f"Session with ID '{session_id}' not found",
            error_code="SESSION_NOT_FOUND",
            details={"session_id": session_id},
        )


class InvalidCredentialsError(SecurityError):
    """Raised when provided credentials are invalid."""

    def __init__(self) -> None:
        super().__init__(
            message="Invalid email or password",
            error_code="INVALID_CREDENTIALS",
        )


class TokenExpiredError(SecurityError):
    """Raised when JWT token has expired."""

    def __init__(self) -> None:
        super().__init__(
            message="Token has expired",
            error_code="TOKEN_EXPIRED",
        )


class InvalidTokenError(SecurityError):
    """Raised when JWT token is invalid."""

    def __init__(self, reason: str | None = None) -> None:
        message = "Invalid token"
        if reason:
            message = f"Invalid token: {reason}"

        super().__init__(
            message=message,
            error_code="INVALID_TOKEN",
            details={"reason": reason} if reason else {},
        )


class DuplicateEmailError(ValidationError):
    """Raised when attempting to register with an existing email."""

    def __init__(self, email: str) -> None:
        super().__init__(
            message=f"Email '{email}' is already registered",
            field="email",
            value=email,
            error_code="DUPLICATE_EMAIL",
        )


class TaskExecutionError(DomainError):
    """Raised when task execution fails."""

    def __init__(self, task_id: str, reason: str) -> None:
        super().__init__(
            message=f"Task execution failed: {reason}",
            error_code="TASK_EXECUTION_FAILED",
            details={"task_id": task_id, "reason": reason},
        )


class LLMServiceError(ExternalServiceError):
    """Raised when LLM service call fails."""

    def __init__(self, model: str, reason: str) -> None:
        super().__init__(
            message=f"LLM service error with model '{model}': {reason}",
            service_name="LLM",
            error_code="LLM_SERVICE_ERROR",
            details={"model": model, "reason": reason},
        )
