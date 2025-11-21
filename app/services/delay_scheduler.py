"""
Delay scheduling service for FitBot.

Calculates natural response delays to make automated responses
feel more human-like.
"""

import random
from datetime import datetime, timedelta
from typing import Optional

import pytz

from app.config import config
from app.utils.logger import LoggerMixin


class DelayScheduler(LoggerMixin):
    """Service for calculating natural response delays."""

    def __init__(self, timezone: str = "Europe/Bratislava"):
        self.tz = pytz.timezone(timezone)
        self.delay_rules = config.delay_rules

    def calculate_send_time(
        self,
        intent: str,
        received_at: Optional[datetime] = None,
    ) -> datetime:
        """
        Calculate when to send a response based on intent and timing rules.

        Args:
            intent: Message intent ('new_client', 'question', 'followup', 'urgent')
            received_at: When the message was received (defaults to now)

        Returns:
            Datetime when the response should be sent
        """
        now = datetime.utcnow()
        received = received_at or now

        # Get base delay for this intent
        base_delay = self._get_base_delay(intent)

        # Apply time-based modifiers
        delay = self._apply_time_modifiers(base_delay, received)

        # Calculate final send time
        send_time = received + timedelta(hours=delay)

        # Ensure we don't send during off hours
        send_time = self._adjust_for_business_hours(send_time)

        self.logger.info(
            f"Calculated delay: {delay:.1f}h for intent '{intent}' "
            f"(send at {send_time.isoformat()})"
        )

        return send_time

    def _get_base_delay(self, intent: str) -> float:
        """
        Get base delay hours for an intent.

        Uses random value within the configured range for natural variation.
        """
        intent_rules = self.delay_rules.get(intent, self.delay_rules.get("question", {}))

        min_hours = intent_rules.get("min_hours", 4)
        max_hours = intent_rules.get("max_hours", 24)

        # Random delay within range
        # Using triangular distribution - more likely to be in middle
        delay = random.triangular(min_hours, max_hours)

        return delay

    def _apply_time_modifiers(
        self,
        base_delay: float,
        received_at: datetime
    ) -> float:
        """
        Apply time-based modifiers to the base delay.

        - Weekend multiplier
        - Evening delay (push to next morning)
        """
        delay = base_delay

        # Convert to local time for day/hour checks
        local_time = received_at.replace(tzinfo=pytz.UTC).astimezone(self.tz)

        # Weekend multiplier (Saturday=5, Sunday=6)
        if local_time.weekday() >= 5:
            multiplier = self.delay_rules.get("weekend_multiplier", 1.5)
            delay *= multiplier
            self.logger.debug(f"Applied weekend multiplier: {multiplier}")

        # Evening modifier - if received after evening_start_hour
        evening_start = self.delay_rules.get("evening_start_hour", 18)
        if local_time.hour >= evening_start:
            # Add hours to push to morning
            morning_hour = self.delay_rules.get("evening_delay_until_hour", 8)
            hours_until_morning = (24 - local_time.hour) + morning_hour
            delay = max(delay, hours_until_morning)
            self.logger.debug(f"Evening modifier: pushing to morning ({hours_until_morning}h)")

        return delay

    def _adjust_for_business_hours(self, send_time: datetime) -> datetime:
        """
        Adjust send time to fall within reasonable hours.

        Avoids sending:
        - Between midnight and 7 AM
        - After 10 PM
        """
        local_time = send_time.replace(tzinfo=pytz.UTC).astimezone(self.tz)

        # Too early (before 7 AM)
        if local_time.hour < 7:
            # Push to 8 AM same day with some randomness
            adjusted = local_time.replace(
                hour=8,
                minute=random.randint(0, 30)
            )
            return adjusted.astimezone(pytz.UTC).replace(tzinfo=None)

        # Too late (after 10 PM)
        if local_time.hour >= 22:
            # Push to next day 8-9 AM
            next_day = local_time + timedelta(days=1)
            adjusted = next_day.replace(
                hour=8,
                minute=random.randint(0, 59)
            )
            return adjusted.astimezone(pytz.UTC).replace(tzinfo=None)

        return send_time

    def is_urgent(self, message_body: str) -> bool:
        """
        Check if a message contains urgent keywords.

        Args:
            message_body: The message text to check

        Returns:
            True if message is urgent, False otherwise
        """
        urgent_keywords = config.urgent_keywords
        message_lower = message_body.lower()

        for keyword in urgent_keywords:
            if keyword.lower() in message_lower:
                self.logger.info(f"Urgent keyword detected: {keyword}")
                return True

        return False

    def get_delay_stats(self, intent: str) -> dict:
        """
        Get delay statistics for an intent type.

        Returns:
            Dictionary with min, max, and typical delay values
        """
        intent_rules = self.delay_rules.get(intent, self.delay_rules.get("question", {}))

        return {
            "intent": intent,
            "min_hours": intent_rules.get("min_hours", 4),
            "max_hours": intent_rules.get("max_hours", 24),
            "alert_trainer": intent_rules.get("alert_trainer", False),
        }
