"""
Tests for the email parser utilities.
"""

import pytest
from datetime import datetime

from app.utils.parser import EmailParser, extract_client_info_from_email


class TestEmailParser:
    """Tests for EmailParser class."""

    def test_parse_email_address_with_name(self):
        """Test parsing email with display name."""
        name, email = EmailParser.parse_email_address(
            "John Doe <john@example.com>"
        )

        assert name == "John Doe"
        assert email == "john@example.com"

    def test_parse_email_address_only(self):
        """Test parsing email without display name."""
        name, email = EmailParser.parse_email_address("jane@example.com")

        assert name == ""
        assert email == "jane@example.com"

    def test_extract_text_from_html(self):
        """Test HTML to plain text conversion."""
        html = """
        <html>
            <body>
                <p>Hello, <b>World</b>!</p>
                <br>
                <p>How are you?</p>
            </body>
        </html>
        """

        text = EmailParser.extract_text_from_html(html)

        assert "Hello" in text
        assert "World" in text
        assert "<b>" not in text

    def test_clean_email_body_removes_quotes(self):
        """Test that quoted replies are removed."""
        body = """
Thanks for the info!

On Jan 1, 2024, someone wrote:
> This is a quoted reply
> that should be removed
"""

        cleaned = EmailParser.clean_email_body(body)

        assert "Thanks for the info" in cleaned
        assert "quoted reply" not in cleaned

    def test_clean_email_body_removes_signature(self):
        """Test that signatures are removed."""
        body = """
See you at the gym!

--
Best regards,
John Doe
Fitness Trainer
"""

        cleaned = EmailParser.clean_email_body(body)

        assert "See you at the gym" in cleaned
        assert "Fitness Trainer" not in cleaned


class TestClientInfoExtraction:
    """Tests for extracting client info from email body."""

    def test_extract_age(self):
        """Test age extraction from text."""
        body = "Ahoj, som 25-ročný a chcem začať cvičiť."

        info = extract_client_info_from_email(body)

        assert info.get("age") == 25

    def test_extract_weight(self):
        """Test weight extraction from text."""
        body = "Vážim 80 kg a chcem schudnúť."

        info = extract_client_info_from_email(body)

        assert info.get("weight_kg") == 80

    def test_extract_height(self):
        """Test height extraction from text."""
        body = "Meriam 180 cm."

        info = extract_client_info_from_email(body)

        assert info.get("height_cm") == 180

    def test_extract_lose_weight_goal(self):
        """Test goal extraction - lose weight."""
        body = "Chcem schudnúť aspoň 10 kilo."

        info = extract_client_info_from_email(body)

        assert "lose_weight" in info.get("goals", [])

    def test_extract_build_muscle_goal(self):
        """Test goal extraction - build muscle."""
        body = "Chcel by som nabrať svaly."

        info = extract_client_info_from_email(body)

        assert "build_muscle" in info.get("goals", [])

    def test_extract_beginner_level(self):
        """Test fitness level extraction - beginner."""
        body = "Som úplný začiatočník, nikdy som necvičil."

        info = extract_client_info_from_email(body)

        assert info.get("fitness_level") == "beginner"

    def test_extract_multiple_info(self):
        """Test extracting multiple pieces of info."""
        body = """
        Ahoj, som 30-ročný a vážim 85 kg.
        Meriam 175 cm. Chcel by som schudnúť a zlepšiť kondíciu.
        Som začiatočník.
        """

        info = extract_client_info_from_email(body)

        assert info.get("age") == 30
        assert info.get("weight_kg") == 85
        assert info.get("height_cm") == 175
        assert "lose_weight" in info.get("goals", [])
        assert info.get("fitness_level") == "beginner"

    def test_no_info_extracted(self):
        """Test when no extractable info is present."""
        body = "Ahoj, môžeš mi pomôcť?"

        info = extract_client_info_from_email(body)

        # Should return empty dict or dict with no values
        assert not info.get("age")
        assert not info.get("weight_kg")
