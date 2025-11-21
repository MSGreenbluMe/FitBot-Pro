"""
Email sending service for FitBot.

Handles sending scheduled emails and managing the send queue.
"""

from datetime import datetime
from pathlib import Path
from typing import List, Optional

from sqlalchemy.orm import Session

from app.config import config
from app.database import db
from app.models import Client, Message, MessageDirection
from app.services.gmail_service import GmailService
from app.utils.logger import LoggerMixin


class EmailSender(LoggerMixin):
    """Service for sending scheduled emails."""

    def __init__(self, gmail_service: Optional[GmailService] = None):
        self.gmail = gmail_service or GmailService()

    def send_scheduled_emails(self) -> List[dict]:
        """
        Send all emails that are due to be sent.

        Returns:
            List of sent email results
        """
        self.logger.info("Checking for scheduled emails to send...")

        results = []
        now = datetime.utcnow()

        with db.session_scope() as session:
            # Get all pending outbound messages that are due
            pending_messages = (
                session.query(Message)
                .filter(
                    Message.direction == MessageDirection.OUTBOUND,
                    Message.scheduled_send_at <= now,
                    Message.sent_at.is_(None),
                )
                .all()
            )

            if not pending_messages:
                self.logger.debug("No scheduled emails to send")
                return []

            self.logger.info(f"Found {len(pending_messages)} email(s) to send")

            for message in pending_messages:
                try:
                    result = self._send_message(message, session)
                    results.append(result)
                except Exception as e:
                    self.logger.error(
                        f"Failed to send message {message.id}: {e}"
                    )
                    results.append({
                        "message_id": message.id,
                        "success": False,
                        "error": str(e),
                    })

        return results

    def _send_message(self, message: Message, session: Session) -> dict:
        """
        Send a single message.

        Args:
            message: Message to send
            session: Database session

        Returns:
            Result dictionary
        """
        # Get client
        client = session.query(Client).filter_by(id=message.client_id).first()

        if not client:
            self.logger.error(f"Client not found for message {message.id}")
            return {
                "message_id": message.id,
                "success": False,
                "error": "Client not found",
            }

        # Prepare attachments
        attachments = []
        if message.attachments:
            for att in message.attachments:
                file_path = att.get("file_path")
                if file_path:
                    full_path = Path(config.programs_storage_path) / file_path
                    if full_path.exists():
                        attachments.append(str(full_path))
                    else:
                        self.logger.warning(f"Attachment not found: {full_path}")

        # Find the original message ID for threading
        original_message_id = None
        if message.thread_id:
            # Get the first inbound message in this thread
            original = (
                session.query(Message)
                .filter(
                    Message.thread_id == message.thread_id,
                    Message.direction == MessageDirection.INBOUND,
                )
                .order_by(Message.created_at.asc())
                .first()
            )
            if original:
                original_message_id = original.gmail_message_id

        # Send email
        gmail_message_id = self.gmail.send_email(
            to=client.email,
            subject=message.subject,
            body=message.body,
            thread_id=message.thread_id,
            attachments=attachments if attachments else None,
            reply_to_message_id=original_message_id,
        )

        if gmail_message_id:
            # Update message record
            message.gmail_message_id = gmail_message_id
            message.sent_at = datetime.utcnow()

            # Update client last contact
            client.last_contact = datetime.utcnow()

            self.logger.info(
                f"Email sent to {client.email} (Message ID: {gmail_message_id})"
            )

            return {
                "message_id": message.id,
                "gmail_message_id": gmail_message_id,
                "client_email": client.email,
                "success": True,
            }
        else:
            self.logger.error(f"Failed to send email to {client.email}")
            return {
                "message_id": message.id,
                "success": False,
                "error": "Gmail API send failed",
            }

    def get_pending_count(self) -> int:
        """
        Get count of pending emails to send.

        Returns:
            Number of pending emails
        """
        with db.session_scope() as session:
            return (
                session.query(Message)
                .filter(
                    Message.direction == MessageDirection.OUTBOUND,
                    Message.sent_at.is_(None),
                )
                .count()
            )

    def get_pending_messages(self, limit: int = 50) -> List[dict]:
        """
        Get list of pending messages.

        Args:
            limit: Maximum number of messages to return

        Returns:
            List of pending message dictionaries
        """
        with db.session_scope() as session:
            messages = (
                session.query(Message)
                .filter(
                    Message.direction == MessageDirection.OUTBOUND,
                    Message.sent_at.is_(None),
                )
                .order_by(Message.scheduled_send_at.asc())
                .limit(limit)
                .all()
            )

            return [
                {
                    "id": m.id,
                    "client_id": m.client_id,
                    "subject": m.subject,
                    "scheduled_send_at": m.scheduled_send_at.isoformat() if m.scheduled_send_at else None,
                    "has_attachments": bool(m.attachments),
                }
                for m in messages
            ]

    def cancel_message(self, message_id: str) -> bool:
        """
        Cancel a pending message.

        Args:
            message_id: ID of the message to cancel

        Returns:
            True if cancelled, False otherwise
        """
        with db.session_scope() as session:
            message = session.query(Message).filter_by(id=message_id).first()

            if not message:
                self.logger.warning(f"Message not found: {message_id}")
                return False

            if message.sent_at:
                self.logger.warning(f"Message already sent: {message_id}")
                return False

            session.delete(message)
            self.logger.info(f"Cancelled message: {message_id}")
            return True

    def reschedule_message(
        self,
        message_id: str,
        new_send_time: datetime
    ) -> bool:
        """
        Reschedule a pending message.

        Args:
            message_id: ID of the message to reschedule
            new_send_time: New scheduled send time

        Returns:
            True if rescheduled, False otherwise
        """
        with db.session_scope() as session:
            message = session.query(Message).filter_by(id=message_id).first()

            if not message:
                self.logger.warning(f"Message not found: {message_id}")
                return False

            if message.sent_at:
                self.logger.warning(f"Message already sent: {message_id}")
                return False

            message.scheduled_send_at = new_send_time
            self.logger.info(
                f"Rescheduled message {message_id} to {new_send_time.isoformat()}"
            )
            return True
