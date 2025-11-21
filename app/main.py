#!/usr/bin/env python3
"""
FitBot - AI-powered Fitness Trainer Mailbot

Main entry point for the FitBot application.

Usage:
    python -m app.main                  # Start the bot
    python -m app.main --init-db        # Initialize database
    python -m app.main --test-gmail     # Test Gmail connection
    python -m app.main --test-ai        # Test Gemini AI connection
"""

import argparse
import signal
import sys
import time
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.config import config
from app.database import db, init_db
from app.services.ai_service import AIService
from app.services.gmail_service import GmailService
from app.tasks.monitor_emails import (
    start_email_monitoring,
    stop_email_monitoring,
)
from app.tasks.send_scheduled import (
    start_send_scheduler,
    stop_send_scheduler,
    get_queue_status,
)
from app.utils.logger import setup_logger

# Setup main logger
logger = setup_logger("fitbot", log_level=config.log_level)

# Flag for graceful shutdown
_running = True


def signal_handler(signum, frame):
    """Handle shutdown signals."""
    global _running
    logger.info(f"Received signal {signum}, shutting down...")
    _running = False


def test_gmail_connection() -> bool:
    """Test Gmail API connection."""
    logger.info("Testing Gmail API connection...")

    gmail = GmailService()
    if gmail.authenticate():
        logger.info("Gmail authentication successful!")

        # Try to fetch recent messages
        messages = gmail.get_unread_messages(max_results=1)
        logger.info(f"Found {len(messages)} unread message(s)")

        return True
    else:
        logger.error("Gmail authentication failed!")
        return False


def test_ai_connection() -> bool:
    """Test Gemini AI connection."""
    logger.info("Testing Gemini AI connection...")

    ai = AIService()
    if ai.configure():
        logger.info("Gemini AI configured successfully!")

        # Try a test generation
        response = ai.generate_response(
            client_message="Test message",
            is_new_client=True,
        )

        if response:
            logger.info(f"Test response generated: {response[:100]}...")
            return True
        else:
            logger.error("Failed to generate test response")
            return False
    else:
        logger.error("Gemini AI configuration failed!")
        return False


def initialize_database():
    """Initialize the database."""
    logger.info("Initializing database...")

    try:
        init_db()
        logger.info("Database initialized successfully!")

        # Log database location
        logger.info(f"Database path: {config.database_path}")

        return True
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        return False


def run_bot():
    """Run the FitBot main loop."""
    global _running

    logger.info("=" * 60)
    logger.info(f"Starting {config.app_name} v1.0.0")
    logger.info(f"Environment: {config.environment}")
    logger.info(f"Trainer: {config.trainer_name}")
    logger.info(f"AI Model: {config.ai_model}")
    logger.info("=" * 60)

    # Initialize database
    if not initialize_database():
        logger.error("Failed to initialize database. Exiting.")
        return 1

    # Test connections
    logger.info("Testing service connections...")

    gmail = GmailService()
    if not gmail.authenticate():
        logger.error("Gmail authentication failed. Exiting.")
        logger.error("Please ensure config/credentials.json exists and run OAuth flow.")
        return 1

    ai = AIService()
    if not ai.configure():
        logger.error("Gemini AI configuration failed. Exiting.")
        logger.error("Please check GEMINI_API_KEY in .env file.")
        return 1

    logger.info("All services connected successfully!")

    # Setup signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    # Start background tasks
    logger.info("Starting background tasks...")

    email_monitor_scheduler = start_email_monitoring()
    send_scheduler = start_send_scheduler()

    logger.info("FitBot is now running!")
    logger.info(f"Checking emails every {config.poll_interval_minutes} minutes")
    logger.info("Press Ctrl+C to stop")

    # Main loop
    try:
        while _running:
            # Periodic status logging
            status = get_queue_status()
            if status["pending_count"] > 0:
                logger.info(f"Emails in queue: {status['pending_count']}")

            time.sleep(60)  # Check status every minute

    except KeyboardInterrupt:
        logger.info("Keyboard interrupt received")

    finally:
        # Cleanup
        logger.info("Shutting down FitBot...")
        stop_email_monitoring()
        stop_send_scheduler()
        logger.info("FitBot stopped")

    return 0


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="FitBot - AI-powered Fitness Trainer Mailbot"
    )

    parser.add_argument(
        "--init-db",
        action="store_true",
        help="Initialize the database",
    )

    parser.add_argument(
        "--test-gmail",
        action="store_true",
        help="Test Gmail API connection",
    )

    parser.add_argument(
        "--test-ai",
        action="store_true",
        help="Test Gemini AI connection",
    )

    parser.add_argument(
        "--status",
        action="store_true",
        help="Show queue status and exit",
    )

    args = parser.parse_args()

    # Handle specific commands
    if args.init_db:
        success = initialize_database()
        return 0 if success else 1

    if args.test_gmail:
        success = test_gmail_connection()
        return 0 if success else 1

    if args.test_ai:
        success = test_ai_connection()
        return 0 if success else 1

    if args.status:
        status = get_queue_status()
        print(f"Pending emails: {status['pending_count']}")
        print(f"Scheduler running: {status['scheduler_running']}")
        if status['next_emails']:
            print("\nNext emails to send:")
            for email in status['next_emails']:
                print(f"  - {email['subject']} (scheduled: {email['scheduled_send_at']})")
        return 0

    # Run the bot
    return run_bot()


if __name__ == "__main__":
    sys.exit(main())
