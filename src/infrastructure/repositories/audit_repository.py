"""Repository for audit log operations."""

import json
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlmodel import Session, select

from src.models.audit_log import AuditLog


class AuditLogRepository:
    """Repository for audit log database operations."""

    def __init__(self, session: Session):
        """Initialize repository with database session.

        Args:
            session: SQLModel database session
        """
        self.session = session

    async def create_log(
        self,
        action: str,
        resource_type: str,
        status: str,
        ip_address: str,
        user_id: int | None = None,
        resource_id: str | None = None,
        user_agent: str | None = None,
        details: dict[str, Any] | None = None,
        error_message: str | None = None,
    ) -> AuditLog:
        """Create a new audit log entry.

        Args:
            action: Type of action performed
            resource_type: Type of resource affected
            status: Status of the action (success, failure, error)
            ip_address: IP address of the client
            user_id: Optional user ID
            resource_id: Optional resource ID
            user_agent: Optional user agent string
            details: Optional additional details as dict (will be JSON serialized)
            error_message: Optional error message

        Returns:
            Created AuditLog instance
        """
        log = AuditLog(
            timestamp=datetime.now(UTC),
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            ip_address=ip_address,
            user_agent=user_agent,
            status=status,
            details=json.dumps(details) if details else None,
            error_message=error_message,
        )
        self.session.add(log)
        self.session.commit()
        self.session.refresh(log)
        return log

    async def get_by_id(self, log_id: int) -> AuditLog | None:
        """Get audit log by ID.

        Args:
            log_id: Audit log ID

        Returns:
            AuditLog instance or None if not found
        """
        return self.session.get(AuditLog, log_id)

    async def get_by_user(
        self,
        user_id: int,
        limit: int = 100,
        offset: int = 0,
    ) -> list[AuditLog]:
        """Get audit logs for a specific user.

        Args:
            user_id: User ID
            limit: Maximum number of logs to return
            offset: Number of logs to skip

        Returns:
            List of AuditLog instances
        """
        statement = (
            select(AuditLog)
            .where(AuditLog.user_id == user_id)
            .order_by(AuditLog.timestamp.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(self.session.exec(statement).all())

    async def get_by_action(
        self,
        action: str,
        limit: int = 100,
        offset: int = 0,
    ) -> list[AuditLog]:
        """Get audit logs for a specific action type.

        Args:
            action: Action type to filter by
            limit: Maximum number of logs to return
            offset: Number of logs to skip

        Returns:
            List of AuditLog instances
        """
        statement = (
            select(AuditLog)
            .where(AuditLog.action == action)
            .order_by(AuditLog.timestamp.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(self.session.exec(statement).all())

    async def get_by_resource(
        self,
        resource_type: str,
        resource_id: str,
        limit: int = 100,
        offset: int = 0,
    ) -> list[AuditLog]:
        """Get audit logs for a specific resource.

        Args:
            resource_type: Type of resource
            resource_id: ID of the resource
            limit: Maximum number of logs to return
            offset: Number of logs to skip

        Returns:
            List of AuditLog instances
        """
        statement = (
            select(AuditLog)
            .where(AuditLog.resource_type == resource_type)
            .where(AuditLog.resource_id == resource_id)
            .order_by(AuditLog.timestamp.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(self.session.exec(statement).all())

    async def get_recent_failures(
        self,
        hours: int = 24,
        limit: int = 100,
    ) -> list[AuditLog]:
        """Get recent failed actions.

        Args:
            hours: Number of hours to look back
            limit: Maximum number of logs to return

        Returns:
            List of AuditLog instances with failure or error status
        """
        cutoff_time = datetime.now(UTC) - timedelta(hours=hours)
        statement = (
            select(AuditLog)
            .where(AuditLog.timestamp >= cutoff_time)
            .where(AuditLog.status.in_(["failure", "error"]))
            .order_by(AuditLog.timestamp.desc())
            .limit(limit)
        )
        return list(self.session.exec(statement).all())

    async def get_suspicious_activity(
        self,
        ip_address: str,
        hours: int = 1,
        min_failures: int = 5,
    ) -> list[AuditLog]:
        """Get suspicious activity from an IP address.

        Args:
            ip_address: IP address to check
            hours: Number of hours to look back
            min_failures: Minimum number of failures to be considered suspicious

        Returns:
            List of AuditLog instances from the IP if failures exceed threshold
        """
        cutoff_time = datetime.now(UTC) - timedelta(hours=hours)
        statement = (
            select(AuditLog)
            .where(AuditLog.ip_address == ip_address)
            .where(AuditLog.timestamp >= cutoff_time)
            .where(AuditLog.status.in_(["failure", "error"]))
            .order_by(AuditLog.timestamp.desc())
        )
        logs = list(self.session.exec(statement).all())

        # Only return if threshold is exceeded
        return logs if len(logs) >= min_failures else []

    async def cleanup_old_logs(self, days: int = 90) -> int:
        """Delete audit logs older than specified days.

        Args:
            days: Number of days to keep logs

        Returns:
            Number of deleted logs
        """
        cutoff_time = datetime.now(UTC) - timedelta(days=days)
        statement = select(AuditLog).where(AuditLog.timestamp < cutoff_time)
        logs = self.session.exec(statement).all()
        count = len(list(logs))

        for log in logs:
            self.session.delete(log)

        self.session.commit()
        return count
