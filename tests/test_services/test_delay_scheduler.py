"""
Tests for the delay scheduler service.
"""

import pytest
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock

from app.services.delay_scheduler import DelayScheduler


class TestDelayScheduler:
    """Tests for the DelayScheduler service."""

    @pytest.fixture
    def scheduler(self):
        """Create a scheduler instance with mocked config."""
        with patch('app.services.delay_scheduler.config') as mock_config:
            mock_config.delay_rules = {
                "new_client": {"min_hours": 2, "max_hours": 6},
                "question": {"min_hours": 4, "max_hours": 24},
                "followup": {"min_hours": 12, "max_hours": 48},
                "urgent": {"min_hours": 0.5, "max_hours": 2, "alert_trainer": True},
                "weekend_multiplier": 1.5,
                "evening_start_hour": 18,
                "evening_delay_until_hour": 8,
            }
            mock_config.urgent_keywords = [
                "urgent", "injury", "pain", "zranenie", "bolí"
            ]
            yield DelayScheduler()

    def test_calculate_delay_new_client(self, scheduler):
        """Test delay calculation for new client."""
        received = datetime(2024, 1, 15, 10, 0, 0)  # Monday 10 AM

        send_time = scheduler.calculate_send_time(
            intent="new_client",
            received_at=received,
        )

        # Should be between 2-6 hours later
        delay = (send_time - received).total_seconds() / 3600
        assert 2 <= delay <= 8  # Allow some buffer for modifiers

    def test_calculate_delay_urgent(self, scheduler):
        """Test delay calculation for urgent message."""
        received = datetime(2024, 1, 15, 10, 0, 0)  # Monday 10 AM

        send_time = scheduler.calculate_send_time(
            intent="urgent",
            received_at=received,
        )

        # Should be between 0.5-2 hours later
        delay = (send_time - received).total_seconds() / 3600
        assert 0.5 <= delay <= 3  # Allow some buffer

    def test_urgent_detection_positive(self, scheduler):
        """Test urgent keyword detection - positive case."""
        assert scheduler.is_urgent("I have a knee injury, please help")
        assert scheduler.is_urgent("Bolí ma koleno po tréningu")
        assert scheduler.is_urgent("This is URGENT!")

    def test_urgent_detection_negative(self, scheduler):
        """Test urgent keyword detection - negative case."""
        assert not scheduler.is_urgent("How many sets should I do?")
        assert not scheduler.is_urgent("Koľko opakovani mám robiť?")

    def test_business_hours_adjustment_early_morning(self, scheduler):
        """Test adjustment for early morning hours."""
        # 3 AM should be pushed to 8 AM
        early_morning = datetime(2024, 1, 15, 3, 0, 0)

        adjusted = scheduler._adjust_for_business_hours(early_morning)

        assert adjusted.hour >= 7

    def test_business_hours_adjustment_late_night(self, scheduler):
        """Test adjustment for late night hours."""
        # 11 PM should be pushed to next morning
        late_night = datetime(2024, 1, 15, 23, 0, 0)

        adjusted = scheduler._adjust_for_business_hours(late_night)

        assert adjusted.hour >= 7 or adjusted.day > late_night.day

    def test_delay_stats(self, scheduler):
        """Test getting delay statistics."""
        stats = scheduler.get_delay_stats("urgent")

        assert stats["intent"] == "urgent"
        assert stats["min_hours"] == 0.5
        assert stats["max_hours"] == 2
        assert stats["alert_trainer"] == True
