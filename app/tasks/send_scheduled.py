"""
Background task for sending scheduled emails.

Periodically checks for emails that are due to be sent.
"""

from typing import Callable, Optional

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.services.email_sender import EmailSender
from app.utils.logger import get_logger

logger = get_logger("send_scheduler_task")

# Global scheduler instance
_scheduler: Optional[BackgroundScheduler] = None
_sender: Optional[EmailSender] = None


def send_scheduled_job():
    """
    Job function that runs periodically to send scheduled emails.
    """
    global _sender

    if not _sender:
        _sender = EmailSender()

    try:
        logger.debug("Running send scheduler job...")
        results = _sender.send_scheduled_emails()

        if results:
            sent_count = sum(1 for r in results if r.get("success"))
            failed_count = len(results) - sent_count

            if sent_count:
                logger.info(f"Sent {sent_count} email(s)")
            if failed_count:
                logger.warning(f"Failed to send {failed_count} email(s)")

    except Exception as e:
        logger.error(f"Send scheduler job failed: {e}")


def start_send_scheduler(
    interval_minutes: int = 1,
    callback: Optional[Callable] = None,
) -> BackgroundScheduler:
    """
    Start the send scheduler background job.

    Args:
        interval_minutes: How often to check for emails to send
        callback: Optional callback to run after each check

    Returns:
        The scheduler instance
    """
    global _scheduler, _sender

    if _scheduler and _scheduler.running:
        logger.warning("Send scheduler already running")
        return _scheduler

    logger.info(f"Starting send scheduler (interval: {interval_minutes} minutes)")

    _scheduler = BackgroundScheduler()

    # Create the job function with optional callback
    def job_with_callback():
        send_scheduled_job()
        if callback:
            try:
                callback()
            except Exception as e:
                logger.error(f"Send scheduler callback failed: {e}")

    # Add the job
    _scheduler.add_job(
        job_with_callback,
        trigger=IntervalTrigger(minutes=interval_minutes),
        id="send_scheduler",
        name="Send Scheduler",
        replace_existing=True,
    )

    _scheduler.start()

    # Run once immediately
    logger.info("Running initial send check...")
    job_with_callback()

    return _scheduler


def stop_send_scheduler():
    """Stop the send scheduler."""
    global _scheduler

    if _scheduler:
        logger.info("Stopping send scheduler...")
        _scheduler.shutdown(wait=False)
        _scheduler = None


def is_send_scheduler_running() -> bool:
    """Check if send scheduler is running."""
    global _scheduler
    return _scheduler is not None and _scheduler.running


def get_queue_status() -> dict:
    """
    Get status of the email send queue.

    Returns:
        Dictionary with queue statistics
    """
    global _sender

    if not _sender:
        _sender = EmailSender()

    pending_count = _sender.get_pending_count()
    pending_messages = _sender.get_pending_messages(limit=10)

    return {
        "pending_count": pending_count,
        "next_emails": pending_messages,
        "scheduler_running": is_send_scheduler_running(),
    }
