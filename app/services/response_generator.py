"""
Response generation service for FitBot.

Orchestrates AI response generation with context from CRM.
"""

from datetime import datetime
from typing import Dict, List, Optional

from sqlalchemy.orm import Session

from app.config import config
from app.models import (
    Client,
    ClientProgram,
    Message,
    MessageDirection,
    MessageIntent,
    Program,
    ProgramStatus,
)
from app.services.ai_service import AIService
from app.services.delay_scheduler import DelayScheduler
from app.services.program_matcher import ProgramMatcher
from app.utils.logger import LoggerMixin


class ResponseGenerator(LoggerMixin):
    """Service for generating AI responses to client emails."""

    def __init__(
        self,
        ai_service: Optional[AIService] = None,
        delay_scheduler: Optional[DelayScheduler] = None,
        program_matcher: Optional[ProgramMatcher] = None,
    ):
        self.ai_service = ai_service or AIService()
        self.delay_scheduler = delay_scheduler or DelayScheduler()
        self.program_matcher = program_matcher or ProgramMatcher()

    def generate_response(
        self,
        client: Client,
        message: Message,
        session: Session,
    ) -> Optional[Dict]:
        """
        Generate and schedule a response to a client message.

        Args:
            client: Client object
            message: Inbound message to respond to
            session: Database session

        Returns:
            Response data dictionary or None if failed
        """
        self.logger.info(f"Generating response for client {client.id}")

        try:
            # Get conversation history
            previous_messages = self._get_conversation_history(
                client_id=client.id,
                session=session,
                limit=5,
            )

            # Get available programs for this client
            available_programs = self.program_matcher.get_matching_programs(
                client=client,
                session=session,
            )

            # Check if this is a new client
            is_new_client = message.intent == MessageIntent.NEW_CLIENT

            # Generate AI response
            response_text = self.ai_service.generate_response(
                client_message=message.body,
                client_name=client.name,
                client_goals=client.goals,
                fitness_level=client.fitness_level.value if client.fitness_level else None,
                previous_messages=[m.to_dict() for m in previous_messages],
                available_programs=[p.to_dict() for p in available_programs],
                is_new_client=is_new_client,
            )

            if not response_text:
                self.logger.error("Failed to generate AI response")
                return None

            # Calculate send delay
            scheduled_time = self.delay_scheduler.calculate_send_time(
                intent=message.intent.value if message.intent else "question",
                received_at=message.received_at or datetime.utcnow(),
            )

            # Check if we should attach a program
            program_to_attach = None
            if self._should_attach_program(response_text, client, session):
                program_to_attach = self.program_matcher.get_best_program(
                    client=client,
                    session=session,
                )

            # Create outbound message
            outbound_message = Message(
                client_id=client.id,
                thread_id=message.thread_id,
                direction=MessageDirection.OUTBOUND,
                subject=self._generate_reply_subject(message.subject),
                body=response_text,
                intent=message.intent,
                ai_generated=True,
                ai_model_used=config.ai_model,
                scheduled_send_at=scheduled_time,
            )

            # Add program attachment if needed
            if program_to_attach:
                outbound_message.attachments = [{
                    "program_id": program_to_attach.id,
                    "file_path": program_to_attach.file_path,
                    "file_name": program_to_attach.name + ".pdf",
                }]

                # Create client program assignment
                client_program = ClientProgram(
                    client_id=client.id,
                    program_id=program_to_attach.id,
                    status=ProgramStatus.ACTIVE,
                )
                session.add(client_program)

                self.logger.info(
                    f"Attached program '{program_to_attach.name}' to response"
                )

            session.add(outbound_message)

            # Handle urgent messages - notify trainer
            if message.intent == MessageIntent.URGENT:
                self._notify_trainer_urgent(client, message)

            self.logger.info(
                f"Response scheduled for {scheduled_time.isoformat()}"
            )

            return {
                "response_id": outbound_message.id,
                "scheduled_at": scheduled_time.isoformat(),
                "has_attachment": program_to_attach is not None,
            }

        except Exception as e:
            self.logger.error(f"Response generation failed: {e}")
            return None

    def _get_conversation_history(
        self,
        client_id: str,
        session: Session,
        limit: int = 5,
    ) -> List[Message]:
        """Get recent conversation history with a client."""
        return (
            session.query(Message)
            .filter_by(client_id=client_id)
            .order_by(Message.created_at.desc())
            .limit(limit)
            .all()
        )[::-1]  # Reverse to chronological order

    def _generate_reply_subject(self, original_subject: str) -> str:
        """Generate reply subject line."""
        if not original_subject:
            return "Re: Váš email"

        if original_subject.lower().startswith("re:"):
            return original_subject

        return f"Re: {original_subject}"

    def _should_attach_program(
        self,
        response_text: str,
        client: Client,
        session: Session,
    ) -> bool:
        """
        Determine if we should attach a program to the response.

        Checks:
        - Response mentions sending a program
        - Client has enough profile info
        - Client doesn't already have an active program of this type
        """
        # Check if response mentions program
        program_keywords = [
            "pripravil som ti",
            "posielam ti",
            "v prílohe",
            "program",
            "tréningový plán",
            "jedálniček",
        ]

        response_lower = response_text.lower()
        mentions_program = any(kw in response_lower for kw in program_keywords)

        if not mentions_program:
            return False

        # Check client has basic info
        if not client.fitness_level or not client.goals:
            return False

        # Check client doesn't have too many active programs
        active_programs = (
            session.query(ClientProgram)
            .filter_by(client_id=client.id, status=ProgramStatus.ACTIVE)
            .count()
        )

        if active_programs >= 2:  # Max 2 active programs
            return False

        return True

    def _notify_trainer_urgent(self, client: Client, message: Message) -> None:
        """Send notification to trainer about urgent message."""
        trainer_email = config.trainer_notification_email

        if not trainer_email:
            self.logger.warning("Trainer email not configured for urgent notifications")
            return

        # This would integrate with a notification service
        # For now, just log it
        self.logger.warning(
            f"URGENT MESSAGE from {client.email}: {message.body[:100]}..."
        )

        # TODO: Implement actual email/SMS notification
        # from app.services.gmail_service import GmailService
        # gmail = GmailService()
        # gmail.send_email(
        #     to=trainer_email,
        #     subject=f"URGENT: Správa od {client.name or client.email}",
        #     body=f"Klient {client.email} poslal urgentné správu:\n\n{message.body}"
        # )
