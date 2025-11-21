"""
Background task for monitoring incoming emails.

Periodically polls Gmail for new messages and processes them.
"""

from typing import Callable, Optional

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.config import config
from app.services.email_monitor import EmailMonitor
from app.utils.logger import get_logger

logger = get_logger("email_monitor_task")

# Global scheduler instance
_scheduler: Optional[BackgroundScheduler] = None
_monitor: Optional[EmailMonitor] = None


def email_monitor_job():
    """
    Job function that runs periodically to check for new emails.
    """
    global _monitor

    if not _monitor:
        _monitor = EmailMonitor()

    try:
        logger.debug("Running email monitor job...")
        results = _monitor.check_for_new_emails()

        if results:
            logger.info(f"Processed {len(results)} email(s)")
            for result in results:
                if result.get("is_new_client"):
                    logger.info(f"New client registered: {result.get('client_email')}")
                if result.get("intent") == "urgent":
                    logger.warning(
                        f"Urgent message from {result.get('client_email')}"
                    )

    except Exception as e:
        logger.error(f"Email monitor job failed: {e}")


def start_email_monitoring(
    interval_minutes: Optional[int] = None,
    callback: Optional[Callable] = None,
) -> BackgroundScheduler:
    """
    Start the email monitoring background scheduler.

    Args:
        interval_minutes: Override poll interval (defaults to config)
        callback: Optional callback to run after each check

    Returns:
        The scheduler instance
    """
    global _scheduler, _monitor

    if _scheduler and _scheduler.running:
        logger.warning("Email monitoring already running")
        return _scheduler

    interval = interval_minutes or config.poll_interval_minutes

    logger.info(f"Starting email monitoring (interval: {interval} minutes)")

    _scheduler = BackgroundScheduler()

    # Create the job function with optional callback
    def job_with_callback():
        email_monitor_job()
        if callback:
            try:
                callback()
            except Exception as e:
                logger.error(f"Monitor callback failed: {e}")

    # Add the job
    _scheduler.add_job(
        job_with_callback,
        trigger=IntervalTrigger(minutes=interval),
        id="email_monitor",
        name="Email Monitor",
        replace_existing=True,
    )

    _scheduler.start()

    # Run once immediately
    logger.info("Running initial email check...")
    job_with_callback()

    return _scheduler


def stop_email_monitoring():
    """Stop the email monitoring scheduler."""
    global _scheduler

    if _scheduler:
        logger.info("Stopping email monitoring...")
        _scheduler.shutdown(wait=False)
        _scheduler = None


def is_monitoring_running() -> bool:
    """Check if email monitoring is running."""
    global _scheduler
    return _scheduler is not None and _scheduler.running
