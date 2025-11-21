"""
Tests for FitBot database models.
"""

import pytest
from datetime import datetime

from app.models import (
    Client,
    Message,
    Program,
    ClientProgram,
    FitnessLevel,
    ClientStatus,
    MessageDirection,
    MessageIntent,
    ProgramType,
    ProgramGoal,
    ProgramStatus,
)


class TestClientModel:
    """Tests for the Client model."""

    def test_create_client(self):
        """Test creating a basic client."""
        client = Client(
            email="test@example.com",
            name="Test User",
        )

        assert client.email == "test@example.com"
        assert client.name == "Test User"
        assert client.status == ClientStatus.ACTIVE  # default

    def test_client_with_fitness_data(self):
        """Test creating a client with fitness data."""
        client = Client(
            email="fitness@example.com",
            name="Fitness User",
            weight_kg=75.5,
            height_cm=180,
            age=30,
            fitness_level=FitnessLevel.INTERMEDIATE,
            goals=["lose_weight", "build_muscle"],
        )

        assert client.weight_kg == 75.5
        assert client.height_cm == 180
        assert client.age == 30
        assert client.fitness_level == FitnessLevel.INTERMEDIATE
        assert "lose_weight" in client.goals

    def test_client_to_dict(self):
        """Test client serialization to dictionary."""
        client = Client(
            email="dict@example.com",
            name="Dict User",
            fitness_level=FitnessLevel.BEGINNER,
        )

        data = client.to_dict()

        assert data["email"] == "dict@example.com"
        assert data["name"] == "Dict User"
        assert data["fitness_level"] == "beginner"


class TestMessageModel:
    """Tests for the Message model."""

    def test_create_inbound_message(self):
        """Test creating an inbound message."""
        message = Message(
            client_id="test-client-id",
            gmail_message_id="gmail-123",
            direction=MessageDirection.INBOUND,
            subject="Test Subject",
            body="Test body content",
            received_at=datetime.utcnow(),
        )

        assert message.direction == MessageDirection.INBOUND
        assert message.subject == "Test Subject"
        assert message.ai_generated == False  # default

    def test_create_outbound_message(self):
        """Test creating an outbound AI-generated message."""
        message = Message(
            client_id="test-client-id",
            direction=MessageDirection.OUTBOUND,
            subject="Re: Test Subject",
            body="AI generated response",
            ai_generated=True,
            ai_model_used="gemini-1.5-flash",
            intent=MessageIntent.QUESTION,
        )

        assert message.direction == MessageDirection.OUTBOUND
        assert message.ai_generated == True
        assert message.ai_model_used == "gemini-1.5-flash"
        assert message.intent == MessageIntent.QUESTION


class TestProgramModel:
    """Tests for the Program model."""

    def test_create_workout_program(self):
        """Test creating a workout program."""
        program = Program(
            name="4-Week Fat Loss",
            type=ProgramType.WORKOUT,
            fitness_level=FitnessLevel.BEGINNER,
            goal=ProgramGoal.LOSE_WEIGHT,
            description="Beginner fat loss program",
            file_path="fat_loss_beginner.pdf",
            duration_weeks=4,
        )

        assert program.name == "4-Week Fat Loss"
        assert program.type == ProgramType.WORKOUT
        assert program.goal == ProgramGoal.LOSE_WEIGHT
        assert program.is_active == True  # default

    def test_create_nutrition_program(self):
        """Test creating a nutrition program."""
        program = Program(
            name="Muscle Building Meal Plan",
            type=ProgramType.NUTRITION,
            fitness_level=FitnessLevel.INTERMEDIATE,
            goal=ProgramGoal.BUILD_MUSCLE,
            file_path="muscle_meal_plan.pdf",
        )

        assert program.type == ProgramType.NUTRITION
        assert program.goal == ProgramGoal.BUILD_MUSCLE


class TestClientProgramModel:
    """Tests for the ClientProgram model."""

    def test_create_client_program(self):
        """Test assigning a program to a client."""
        client_program = ClientProgram(
            client_id="client-123",
            program_id="program-456",
            status=ProgramStatus.ACTIVE,
        )

        assert client_program.status == ProgramStatus.ACTIVE
        assert client_program.completed_at is None

    def test_complete_program(self):
        """Test marking a program as completed."""
        client_program = ClientProgram(
            client_id="client-123",
            program_id="program-456",
        )

        client_program.status = ProgramStatus.COMPLETED
        client_program.completed_at = datetime.utcnow()
        client_program.progress_notes = "Completed successfully"

        assert client_program.status == ProgramStatus.COMPLETED
        assert client_program.completed_at is not None
