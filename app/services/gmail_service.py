"""
Gmail API service for FitBot.

Provides functionality to:
- Authenticate with Gmail API (OAuth 2.0)
- Fetch unread emails
- Send emails with attachments
- Mark emails as read
"""

import base64
import os
import pickle
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from mimetypes import guess_type
from pathlib import Path
from typing import List, Optional

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from app.config import config
from app.utils.logger import LoggerMixin
from app.utils.parser import EmailParser


# Gmail API scopes
SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/gmail.modify",
]


class GmailService(LoggerMixin):
    """Gmail API wrapper service."""

    def __init__(self):
        self._service = None
        self._credentials = None

    def authenticate(self) -> bool:
        """
        Authenticate with Gmail API using OAuth 2.0.

        Returns:
            True if authentication successful, False otherwise
        """
        try:
            creds = None
            token_path = Path("config/token.json")
            credentials_path = Path(config.gmail_credentials_path)

            # Check for existing token
            if token_path.exists():
                with open(token_path, "rb") as token:
                    creds = pickle.load(token)

            # If no valid credentials, authenticate
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    self.logger.info("Refreshing expired credentials")
                    creds.refresh(Request())
                else:
                    if not credentials_path.exists():
                        self.logger.error(f"Credentials file not found: {credentials_path}")
                        return False

                    self.logger.info("Initiating OAuth flow")
                    flow = InstalledAppFlow.from_client_secrets_file(
                        str(credentials_path), SCOPES
                    )
                    creds = flow.run_local_server(port=0)

                # Save credentials for next run
                with open(token_path, "wb") as token:
                    pickle.dump(creds, token)

            self._credentials = creds
            self._service = build("gmail", "v1", credentials=creds)
            self.logger.info("Gmail API authentication successful")
            return True

        except Exception as e:
            self.logger.error(f"Gmail authentication failed: {e}")
            return False

    @property
    def service(self):
        """Get the Gmail API service, authenticating if needed."""
        if not self._service:
            self.authenticate()
        return self._service

    def get_unread_messages(
        self,
        max_results: int = 20,
        query: Optional[str] = None
    ) -> List[dict]:
        """
        Fetch unread messages from inbox.

        Args:
            max_results: Maximum number of messages to fetch
            query: Additional Gmail query string

        Returns:
            List of parsed email messages
        """
        try:
            # Build query
            q = "is:unread"
            if query:
                q += f" {query}"

            # Get message list
            results = self.service.users().messages().list(
                userId="me",
                q=q,
                maxResults=max_results,
            ).execute()

            messages = results.get("messages", [])

            if not messages:
                self.logger.debug("No unread messages found")
                return []

            self.logger.info(f"Found {len(messages)} unread message(s)")

            # Fetch full message details
            parsed_messages = []
            for msg in messages:
                try:
                    full_message = self.service.users().messages().get(
                        userId="me",
                        id=msg["id"],
                        format="full",
                    ).execute()

                    parsed = EmailParser.parse_gmail_message(full_message)
                    parsed_messages.append(parsed)

                except HttpError as e:
                    self.logger.warning(f"Failed to fetch message {msg['id']}: {e}")
                    continue

            return parsed_messages

        except HttpError as e:
            self.logger.error(f"Failed to fetch messages: {e}")
            return []

    def mark_as_read(self, message_id: str) -> bool:
        """
        Mark a message as read.

        Args:
            message_id: Gmail message ID

        Returns:
            True if successful, False otherwise
        """
        try:
            self.service.users().messages().modify(
                userId="me",
                id=message_id,
                body={"removeLabelIds": ["UNREAD"]},
            ).execute()

            self.logger.debug(f"Marked message {message_id} as read")
            return True

        except HttpError as e:
            self.logger.error(f"Failed to mark message as read: {e}")
            return False

    def send_email(
        self,
        to: str,
        subject: str,
        body: str,
        thread_id: Optional[str] = None,
        attachments: Optional[List[str]] = None,
        reply_to_message_id: Optional[str] = None,
    ) -> Optional[str]:
        """
        Send an email.

        Args:
            to: Recipient email address
            subject: Email subject
            body: Email body (plain text)
            thread_id: Gmail thread ID (for replies)
            attachments: List of file paths to attach
            reply_to_message_id: Original message ID (for threading)

        Returns:
            Sent message ID if successful, None otherwise
        """
        try:
            # Create message
            if attachments:
                message = MIMEMultipart()
                message.attach(MIMEText(body, "plain", "utf-8"))

                # Add attachments
                for file_path in attachments:
                    attachment = self._create_attachment(file_path)
                    if attachment:
                        message.attach(attachment)
            else:
                message = MIMEText(body, "plain", "utf-8")

            message["to"] = to
            message["from"] = config.email_address
            message["subject"] = subject

            # Add references for threading
            if reply_to_message_id:
                message["In-Reply-To"] = reply_to_message_id
                message["References"] = reply_to_message_id

            # Encode message
            raw_message = base64.urlsafe_b64encode(
                message.as_bytes()
            ).decode("utf-8")

            body_data = {"raw": raw_message}

            # Add thread ID for replies
            if thread_id:
                body_data["threadId"] = thread_id

            # Send
            sent_message = self.service.users().messages().send(
                userId="me",
                body=body_data,
            ).execute()

            message_id = sent_message.get("id")
            self.logger.info(f"Email sent successfully to {to} (ID: {message_id})")
            return message_id

        except HttpError as e:
            self.logger.error(f"Failed to send email to {to}: {e}")
            return None
        except Exception as e:
            self.logger.error(f"Unexpected error sending email: {e}")
            return None

    def _create_attachment(self, file_path: str) -> Optional[MIMEBase]:
        """
        Create a MIME attachment from a file.

        Args:
            file_path: Path to the file

        Returns:
            MIMEBase attachment or None if failed
        """
        try:
            path = Path(file_path)
            if not path.exists():
                self.logger.warning(f"Attachment file not found: {file_path}")
                return None

            # Guess MIME type
            mime_type, _ = guess_type(str(path))
            if mime_type is None:
                mime_type = "application/octet-stream"

            main_type, sub_type = mime_type.split("/", 1)

            with open(path, "rb") as f:
                attachment = MIMEBase(main_type, sub_type)
                attachment.set_payload(f.read())

            # Encode in base64
            from email import encoders
            encoders.encode_base64(attachment)

            attachment.add_header(
                "Content-Disposition",
                "attachment",
                filename=path.name,
            )

            return attachment

        except Exception as e:
            self.logger.error(f"Failed to create attachment: {e}")
            return None

    def get_thread_messages(self, thread_id: str) -> List[dict]:
        """
        Get all messages in a thread.

        Args:
            thread_id: Gmail thread ID

        Returns:
            List of parsed messages in the thread
        """
        try:
            thread = self.service.users().threads().get(
                userId="me",
                id=thread_id,
                format="full",
            ).execute()

            messages = []
            for msg in thread.get("messages", []):
                parsed = EmailParser.parse_gmail_message(msg)
                messages.append(parsed)

            return messages

        except HttpError as e:
            self.logger.error(f"Failed to fetch thread {thread_id}: {e}")
            return []
