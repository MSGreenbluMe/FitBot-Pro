"""
Email parsing utilities for FitBot.

Provides functions to parse and process email content from Gmail API.
"""

import base64
import re
from email.utils import parseaddr
from html import unescape
from typing import Optional, Tuple

from app.utils.logger import get_logger

logger = get_logger("parser")


class EmailParser:
    """Parser for Gmail API email messages."""

    @staticmethod
    def parse_email_address(email_string: str) -> Tuple[str, str]:
        """
        Parse email address string into name and email.

        Args:
            email_string: Raw email string (e.g., "John Doe <john@example.com>")

        Returns:
            Tuple of (name, email)
        """
        name, email = parseaddr(email_string)
        return name.strip(), email.strip().lower()

    @staticmethod
    def decode_base64(data: str) -> str:
        """
        Decode base64 encoded string (URL-safe variant).

        Args:
            data: Base64 encoded string

        Returns:
            Decoded string
        """
        try:
            # Gmail uses URL-safe base64
            decoded = base64.urlsafe_b64decode(data)
            return decoded.decode("utf-8", errors="replace")
        except Exception as e:
            logger.warning(f"Failed to decode base64 data: {e}")
            return ""

    @staticmethod
    def extract_text_from_html(html: str) -> str:
        """
        Extract plain text from HTML content.

        Args:
            html: HTML string

        Returns:
            Plain text content
        """
        if not html:
            return ""

        # Remove scripts and styles
        text = re.sub(r"<script[^>]*>.*?</script>", "", html, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(r"<style[^>]*>.*?</style>", "", text, flags=re.DOTALL | re.IGNORECASE)

        # Replace br and p tags with newlines
        text = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)
        text = re.sub(r"</p>", "\n\n", text, flags=re.IGNORECASE)

        # Remove all remaining HTML tags
        text = re.sub(r"<[^>]+>", "", text)

        # Decode HTML entities
        text = unescape(text)

        # Clean up whitespace
        text = re.sub(r"\n{3,}", "\n\n", text)
        text = re.sub(r" +", " ", text)

        return text.strip()

    @staticmethod
    def clean_email_body(body: str) -> str:
        """
        Clean email body by removing quoted replies and signatures.

        Args:
            body: Raw email body text

        Returns:
            Cleaned email body
        """
        if not body:
            return ""

        lines = body.split("\n")
        cleaned_lines = []

        for line in lines:
            # Stop at quoted reply indicators
            if line.strip().startswith(">"):
                break
            if re.match(r"^On .+ wrote:$", line.strip()):
                break
            if re.match(r"^-{3,}.*Original Message.*-{3,}$", line.strip(), re.IGNORECASE):
                break
            if re.match(r"^_{3,}$", line.strip()):
                break

            # Stop at common signature indicators
            if line.strip() == "--":
                break
            if re.match(r"^(Best regards|S pozdravom|Pozdravujem|Cheers|Thanks),?$", line.strip(), re.IGNORECASE):
                # Include this line but stop after
                cleaned_lines.append(line)
                break

            cleaned_lines.append(line)

        return "\n".join(cleaned_lines).strip()

    @classmethod
    def parse_gmail_message(cls, message: dict) -> dict:
        """
        Parse a Gmail API message into a structured format.

        Args:
            message: Raw Gmail API message response

        Returns:
            Parsed message dictionary with:
                - id: Gmail message ID
                - thread_id: Gmail thread ID
                - subject: Email subject
                - sender_email: Sender's email address
                - sender_name: Sender's name
                - body: Plain text body
                - body_html: HTML body (if available)
                - received_at: Timestamp
        """
        result = {
            "id": message.get("id", ""),
            "thread_id": message.get("threadId", ""),
            "subject": "",
            "sender_email": "",
            "sender_name": "",
            "body": "",
            "body_html": "",
            "received_at": None,
        }

        # Parse headers
        headers = {}
        payload = message.get("payload", {})
        for header in payload.get("headers", []):
            headers[header["name"].lower()] = header["value"]

        # Extract subject
        result["subject"] = headers.get("subject", "")

        # Extract sender
        from_header = headers.get("from", "")
        result["sender_name"], result["sender_email"] = cls.parse_email_address(from_header)

        # Extract timestamp
        internal_date = message.get("internalDate")
        if internal_date:
            from datetime import datetime
            result["received_at"] = datetime.fromtimestamp(int(internal_date) / 1000)

        # Extract body
        body_plain, body_html = cls._extract_body(payload)
        result["body"] = cls.clean_email_body(body_plain)
        result["body_html"] = body_html

        # If no plain text body, extract from HTML
        if not result["body"] and body_html:
            result["body"] = cls.clean_email_body(cls.extract_text_from_html(body_html))

        return result

    @classmethod
    def _extract_body(cls, payload: dict) -> Tuple[str, str]:
        """
        Extract plain text and HTML body from Gmail message payload.

        Args:
            payload: Gmail message payload

        Returns:
            Tuple of (plain_text_body, html_body)
        """
        body_plain = ""
        body_html = ""

        mime_type = payload.get("mimeType", "")
        body_data = payload.get("body", {}).get("data", "")

        if body_data:
            decoded = cls.decode_base64(body_data)
            if "html" in mime_type.lower():
                body_html = decoded
            else:
                body_plain = decoded

        # Handle multipart messages
        parts = payload.get("parts", [])
        for part in parts:
            part_mime = part.get("mimeType", "")
            part_data = part.get("body", {}).get("data", "")

            if part_data:
                decoded = cls.decode_base64(part_data)
                if "html" in part_mime.lower():
                    body_html = decoded
                elif "plain" in part_mime.lower():
                    body_plain = decoded

            # Recursively check nested parts
            if part.get("parts"):
                nested_plain, nested_html = cls._extract_body(part)
                if nested_plain:
                    body_plain = nested_plain
                if nested_html:
                    body_html = nested_html

        return body_plain, body_html


def extract_client_info_from_email(body: str) -> dict:
    """
    Extract potential client information from email body.

    Looks for patterns like:
    - Age mentions: "som 25-ročný", "mám 30 rokov"
    - Weight mentions: "vážim 80 kg", "80kg"
    - Height mentions: "meraj 180 cm", "180cm"
    - Goals: "chcem schudnúť", "nabrať svaly"

    Args:
        body: Email body text

    Returns:
        Dictionary with extracted info (may be empty)
    """
    info = {}

    # Age patterns (Slovak/Czech)
    age_patterns = [
        r"(?:som|mám)\s*(\d{1,2})[\s-]*(?:ročn|rok|let)",
        r"vek[:\s]+(\d{1,2})",
        r"(\d{1,2})\s*(?:rokov|let)",
    ]
    for pattern in age_patterns:
        match = re.search(pattern, body, re.IGNORECASE)
        if match:
            age = int(match.group(1))
            if 10 <= age <= 100:  # Sanity check
                info["age"] = age
                break

    # Weight patterns
    weight_patterns = [
        r"váž[ia]m?\s*(\d{2,3})\s*(?:kg|kilo)",
        r"(\d{2,3})\s*kg",
        r"hmotnosť[:\s]+(\d{2,3})",
    ]
    for pattern in weight_patterns:
        match = re.search(pattern, body, re.IGNORECASE)
        if match:
            weight = float(match.group(1))
            if 30 <= weight <= 300:  # Sanity check
                info["weight_kg"] = weight
                break

    # Height patterns
    height_patterns = [
        r"meria[ma]?\s*(\d{2,3})\s*(?:cm|centi)",
        r"(\d{2,3})\s*cm",
        r"výška[:\s]+(\d{2,3})",
    ]
    for pattern in height_patterns:
        match = re.search(pattern, body, re.IGNORECASE)
        if match:
            height = float(match.group(1))
            if 100 <= height <= 250:  # Sanity check
                info["height_cm"] = height
                break

    # Goal patterns
    goals = []
    goal_patterns = {
        "lose_weight": r"(?:chcem|chcel|potrebujem)?\s*(?:schudnúť|zhodiť|chudnúť|stratiť váhu)",
        "build_muscle": r"(?:chcem|chcel|potrebujem)?\s*(?:nabrať|naberať|budovať)\s*(?:svaly|svalov|svalovú)",
        "maintain": r"(?:chcem|chcel|potrebujem)?\s*(?:udržať|udržiavať|zachovať)",
        "endurance": r"(?:chcem|chcel|potrebujem)?\s*(?:kondíciu|kondícia|kardio|výdrž|beh)",
    }
    for goal, pattern in goal_patterns.items():
        if re.search(pattern, body, re.IGNORECASE):
            goals.append(goal)

    if goals:
        info["goals"] = goals

    # Fitness level indicators
    beginner_keywords = ["začiatočník", "začínám", "nikdy som", "prvýkrát", "nováčik"]
    advanced_keywords = ["pokročilý", "skúsený", "roky cvičím", "dlho trénujem"]

    body_lower = body.lower()
    if any(kw in body_lower for kw in beginner_keywords):
        info["fitness_level"] = "beginner"
    elif any(kw in body_lower for kw in advanced_keywords):
        info["fitness_level"] = "advanced"

    return info
