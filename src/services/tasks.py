"""Background tasks for async processing."""

from typing import Any

from src.core.celery_app import celery_app
from src.core.logging import get_logger

logger = get_logger(__name__)


@celery_app.task(name="tasks.process_agent_task")
def process_agent_task(task_id: str, task_data: dict[str, Any]) -> dict[str, Any]:
    """Process agent task in background.

    Args:
        task_id: Task ID
        task_data: Task data including input

    Returns:
        Task result
    """
    logger.info("processing_agent_task", task_id=task_id)

    try:
        # This would normally call the agent service
        # For now, simulate processing
        import random
        import time

        time.sleep(random.uniform(1, 5))  # Simulate work

        result = {
            "task_id": task_id,
            "status": "completed",
            "output": {"result": "Task completed successfully"},
        }

        logger.info("agent_task_completed", task_id=task_id)
        return result

    except Exception as e:
        logger.error("agent_task_failed", task_id=task_id, error=str(e))
        return {
            "task_id": task_id,
            "status": "failed",
            "error": str(e),
        }


@celery_app.task(name="tasks.send_email_notification")
def send_email_notification(recipient: str, subject: str, body: str) -> dict[str, Any]:
    """Send email notification in background.

    Args:
        recipient: Email recipient
        subject: Email subject
        body: Email body

    Returns:
        Send result
    """
    logger.info("sending_email", recipient=recipient, subject=subject)

    try:
        # Simulate email sending
        import time

        time.sleep(1)

        logger.info("email_sent", recipient=recipient)
        return {"status": "sent", "recipient": recipient}

    except Exception as e:
        logger.error("email_send_failed", recipient=recipient, error=str(e))
        return {"status": "failed", "error": str(e)}


@celery_app.task(name="tasks.cleanup_old_data")
def cleanup_old_data(days_old: int = 30) -> dict[str, Any]:
    """Cleanup old data in background.

    Args:
        days_old: Number of days old to clean

    Returns:
        Cleanup result
    """
    logger.info("cleaning_up_old_data", days_old=days_old)

    try:
        # Simulate cleanup
        import time

        time.sleep(2)

        deleted_count = 100  # Simulated

        logger.info("old_data_cleaned", deleted_count=deleted_count)
        return {"status": "completed", "deleted_count": deleted_count}

    except Exception as e:
        logger.error("cleanup_failed", error=str(e))
        return {"status": "failed", "error": str(e)}


@celery_app.task(name="tasks.generate_report")
def generate_report(report_type: str, parameters: dict[str, Any]) -> dict[str, Any]:
    """Generate report in background.

    Args:
        report_type: Type of report to generate
        parameters: Report parameters

    Returns:
        Report generation result
    """
    logger.info("generating_report", report_type=report_type)

    try:
        # Simulate report generation
        import time

        time.sleep(3)

        report_url = f"/reports/{report_type}/12345.pdf"

        logger.info("report_generated", report_type=report_type, url=report_url)
        return {"status": "completed", "report_url": report_url}

    except Exception as e:
        logger.error("report_generation_failed", report_type=report_type, error=str(e))
        return {"status": "failed", "error": str(e)}
