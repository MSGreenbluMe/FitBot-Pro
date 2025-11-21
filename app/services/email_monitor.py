"""
Email monitoring service for FitBot.

Polls Gmail for new messages and processes them through the response pipeline.
"""

from datetime import datetime
from typing import List, Optional

from app.config import config
from app.database import db
from app.models import Client, Message, MessageDirection, MessageIntent
from app.services.gmail_service import GmailService
from app.services.response_generator import ResponseGenerator
from app.utils.logger import LoggerMixin
from app.utils.parser import extract_client_info_from_email


class EmailMonitor(LoggerMixin):
    """Service for monitoring and processing incoming emails."""

    def __init__(
        self,
        gmail_service: Optional[GmailService] = None,
        response_generator: Optional[ResponseGenerator] = None,
    ):
        self.gmail = gmail_service or GmailService()
        self.response_generator = response_generator or ResponseGenerator()

    def check_for_new_emails(self) -> List[dict]:
        """
        Check for new unread emails and process them.

        Returns:
            List of processed email data
        """
        self.logger.info("Checking for new emails...")

        try:
            # Fetch unread messages
            messages = self.gmail.get_unread_messages(
                max_results=config.max_emails_per_poll
            )

            if not messages:
                self.logger.info("No new emails found")
                return []

            self.logger.info(f"Found {len(messages)} new email(s)")

            processed = []
            for msg in messages:
                try:
                    result = self.process_email(msg)
                    if result:
                        processed.append(result)
                except Exception as e:
                    self.logger.error(f"Failed to process email {msg.get('id')}: {e}")
                    continue

            return processed

        except Exception as e:
            self.logger.error(f"Email check failed: {e}")
            return []

    def process_email(self, email_data: dict) -> Optional[dict]:
        """
        Process a single incoming email.

        Args:
            email_data: Parsed email data from Gmail

        Returns:
            Processing result dictionary or None if failed
        """
        sender_email = email_data.get("sender_email", "").lower()
        sender_name = email_data.get("sender_name", "")
        subject = email_data.get("subject", "")
        body = email_data.get("body", "")
        gmail_id = email_data.get("id", "")
        thread_id = email_data.get("thread_id", "")
        received_at = email_data.get("received_at")

        self.logger.info(f"Processing email from {sender_email}: {subject[:50]}...")

        if not sender_email or not body:
            self.logger.warning("Invalid email: missing sender or body")
            return None

        # Check if this message was already processed
        with db.session_scope() as session:
            existing = session.query(Message).filter_by(
                gmail_message_id=gmail_id
            ).first()

            if existing:
                self.logger.info(f"Email {gmail_id} already processed, skipping")
                # Mark as read anyway
                self.gmail.mark_as_read(gmail_id)
                return None

            # Find or create client
            client = session.query(Client).filter_by(email=sender_email).first()
            is_new_client = False

            if not client:
                self.logger.info(f"Creating new client for {sender_email}")
                client = self._create_new_client(session, sender_email, sender_name, body)
                is_new_client = True
            else:
                # Update last contact
                client.last_contact = datetime.utcnow()
                # Try to update client info from email
                self._update_client_from_email(client, body)

            # Save inbound message
            inbound_message = Message(
                client_id=client.id,
                gmail_message_id=gmail_id,
                thread_id=thread_id,
                direction=MessageDirection.INBOUND,
                subject=subject,
                body=body,
                received_at=received_at or datetime.utcnow(),
            )

            session.add(inbound_message)
            session.flush()  # Get the message ID

            # Classify intent
            intent = self.response_generator.ai_service.classify_intent(
                body, is_new_client=is_new_client
            )
            inbound_message.intent = MessageIntent(intent)

            self.logger.info(f"Message intent classified as: {intent}")

            # Generate response
            response_data = self.response_generator.generate_response(
                client=client,
                message=inbound_message,
                session=session,
            )

            session.commit()

        # Mark email as read in Gmail
        self.gmail.mark_as_read(gmail_id)

        return {
            "email_id": gmail_id,
            "client_email": sender_email,
            "client_id": client.id,
            "is_new_client": is_new_client,
            "intent": intent,
            "response_scheduled": response_data is not None,
        }

    def _create_new_client(
        self,
        session,
        email: str,
        name: str,
        email_body: str
    ) -> Client:
        """
        Create a new client from email data.

        Args:
            session: Database session
            email: Client's email address
            name: Client's name (from email header)
            email_body: Email body to extract additional info

        Returns:
            Created Client object
        """
        # Extract any info we can from the email
        extracted_info = extract_client_info_from_email(email_body)

        client = Client(
            email=email,
            name=name or None,
            fitness_level=extracted_info.get("fitness_level"),
            goals=extracted_info.get("goals", []),
            weight_kg=extracted_info.get("weight_kg"),
            height_cm=extracted_info.get("height_cm"),
            age=extracted_info.get("age"),
            started_date=datetime.utcnow(),
            last_contact=datetime.utcnow(),
        )

        session.add(client)
        session.flush()

        self.logger.info(f"Created new client: {client.id} ({email})")
        return client

    def _update_client_from_email(self, client: Client, email_body: str) -> None:
        """
        Update client info from email body if new info is found.

        Args:
            client: Client object to update
            email_body: Email body to extract info from
        """
        extracted = extract_client_info_from_email(email_body)

        # Only update fields that are currently empty/None
        if extracted.get("age") and not client.age:
            client.age = extracted["age"]

        if extracted.get("weight_kg") and not client.weight_kg:
            client.weight_kg = extracted["weight_kg"]

        if extracted.get("height_cm") and not client.height_cm:
            client.height_cm = extracted["height_cm"]

        if extracted.get("fitness_level") and not client.fitness_level:
            from app.models import FitnessLevel
            client.fitness_level = FitnessLevel(extracted["fitness_level"])

        if extracted.get("goals"):
            existing_goals = client.goals or []
            new_goals = list(set(existing_goals + extracted["goals"]))
            if new_goals != existing_goals:
                client.goals = new_goals
