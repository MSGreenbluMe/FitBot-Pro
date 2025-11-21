"""
SQLAlchemy ORM models for FitBot.

Defines the database schema for:
- Clients (CRM)
- Messages (email communication)
- Programs (training/nutrition plans)
- ClientPrograms (program assignments)
- Config (system configuration)
"""

import uuid
from datetime import datetime
from enum import Enum as PyEnum
from typing import List, Optional

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    create_engine,
)
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()


def generate_uuid() -> str:
    """Generate a UUID string for primary keys."""
    return str(uuid.uuid4())


# Enums
class FitnessLevel(PyEnum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class ClientStatus(PyEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    PAUSED = "paused"


class ClientTier(PyEnum):
    BASIC = "basic"
    STANDARD = "standard"
    PREMIUM = "premium"


class MessageDirection(PyEnum):
    INBOUND = "inbound"
    OUTBOUND = "outbound"


class MessageIntent(PyEnum):
    QUESTION = "question"
    NEW_CLIENT = "new_client"
    FOLLOWUP = "followup"
    URGENT = "urgent"
    FEEDBACK = "feedback"


class ProgramType(PyEnum):
    WORKOUT = "workout"
    NUTRITION = "nutrition"


class ProgramGoal(PyEnum):
    LOSE_WEIGHT = "lose_weight"
    BUILD_MUSCLE = "build_muscle"
    MAINTAIN = "maintain"
    ENDURANCE = "endurance"


class ProgramStatus(PyEnum):
    ACTIVE = "active"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class Client(Base):
    """Client (Klient) model - CRM database entry."""

    __tablename__ = "clients"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    email = Column(String(255), unique=True, nullable=False, index=True)
    name = Column(String(255))
    phone = Column(String(50))

    # Fitness data
    weight_kg = Column(Float)
    height_cm = Column(Float)
    age = Column(Integer)
    fitness_level = Column(
        Enum(FitnessLevel), default=FitnessLevel.BEGINNER
    )
    goals = Column(JSON, default=list)  # List of goals

    # Medical/restrictions
    injuries = Column(Text)
    dietary_restrictions = Column(JSON, default=list)

    # Status
    status = Column(Enum(ClientStatus), default=ClientStatus.ACTIVE)
    tier = Column(Enum(ClientTier), default=ClientTier.BASIC)
    started_date = Column(DateTime, default=datetime.utcnow)
    last_contact = Column(DateTime)

    # Metadata
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    messages = relationship("Message", back_populates="client", cascade="all, delete-orphan")
    programs = relationship("ClientProgram", back_populates="client", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Client(id={self.id}, email={self.email}, name={self.name})>"

    def to_dict(self) -> dict:
        """Convert client to dictionary for API responses."""
        return {
            "id": self.id,
            "email": self.email,
            "name": self.name,
            "phone": self.phone,
            "weight_kg": self.weight_kg,
            "height_cm": self.height_cm,
            "age": self.age,
            "fitness_level": self.fitness_level.value if self.fitness_level else None,
            "goals": self.goals,
            "injuries": self.injuries,
            "dietary_restrictions": self.dietary_restrictions,
            "status": self.status.value if self.status else None,
            "tier": self.tier.value if self.tier else None,
            "started_date": self.started_date.isoformat() if self.started_date else None,
            "last_contact": self.last_contact.isoformat() if self.last_contact else None,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class Message(Base):
    """Message model - Email communication history."""

    __tablename__ = "messages"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    client_id = Column(String(36), ForeignKey("clients.id", ondelete="CASCADE"), nullable=False, index=True)

    # Email metadata
    gmail_message_id = Column(String(255), unique=True)
    thread_id = Column(String(255))
    direction = Column(Enum(MessageDirection), nullable=False)

    # Content
    subject = Column(String(500))
    body = Column(Text, nullable=False)
    body_html = Column(Text)
    attachments = Column(JSON, default=list)

    # Processing
    intent = Column(Enum(MessageIntent))
    ai_generated = Column(Boolean, default=False)
    ai_model_used = Column(String(100))

    # Timing
    received_at = Column(DateTime)
    scheduled_send_at = Column(DateTime, index=True)
    sent_at = Column(DateTime)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    client = relationship("Client", back_populates="messages")

    def __repr__(self) -> str:
        return f"<Message(id={self.id}, direction={self.direction}, subject={self.subject[:30] if self.subject else ''})>"

    def to_dict(self) -> dict:
        """Convert message to dictionary for API responses."""
        return {
            "id": self.id,
            "client_id": self.client_id,
            "gmail_message_id": self.gmail_message_id,
            "thread_id": self.thread_id,
            "direction": self.direction.value if self.direction else None,
            "subject": self.subject,
            "body": self.body,
            "body_html": self.body_html,
            "attachments": self.attachments,
            "intent": self.intent.value if self.intent else None,
            "ai_generated": self.ai_generated,
            "ai_model_used": self.ai_model_used,
            "received_at": self.received_at.isoformat() if self.received_at else None,
            "scheduled_send_at": self.scheduled_send_at.isoformat() if self.scheduled_send_at else None,
            "sent_at": self.sent_at.isoformat() if self.sent_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Program(Base):
    """Program model - Training and nutrition plans."""

    __tablename__ = "programs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(255), nullable=False)
    type = Column(Enum(ProgramType), nullable=False)

    # Targeting
    fitness_level = Column(Enum(FitnessLevel))
    goal = Column(Enum(ProgramGoal))

    # Content
    description = Column(Text)
    file_path = Column(String(500), nullable=False)
    duration_weeks = Column(Integer)

    # Metadata
    tags = Column(JSON, default=list)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    client_programs = relationship("ClientProgram", back_populates="program")

    def __repr__(self) -> str:
        return f"<Program(id={self.id}, name={self.name}, type={self.type})>"

    def to_dict(self) -> dict:
        """Convert program to dictionary for API responses."""
        return {
            "id": self.id,
            "name": self.name,
            "type": self.type.value if self.type else None,
            "fitness_level": self.fitness_level.value if self.fitness_level else None,
            "goal": self.goal.value if self.goal else None,
            "description": self.description,
            "file_path": self.file_path,
            "duration_weeks": self.duration_weeks,
            "tags": self.tags,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class ClientProgram(Base):
    """ClientProgram model - Program assignments to clients."""

    __tablename__ = "client_programs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    client_id = Column(String(36), ForeignKey("clients.id", ondelete="CASCADE"), nullable=False, index=True)
    program_id = Column(String(36), ForeignKey("programs.id", ondelete="CASCADE"), nullable=False)

    # Assignment
    assigned_at = Column(DateTime, default=datetime.utcnow)
    assigned_via_message_id = Column(String(36), ForeignKey("messages.id", ondelete="SET NULL"))

    # Progress
    status = Column(Enum(ProgramStatus), default=ProgramStatus.ACTIVE)
    progress_notes = Column(Text)
    completed_at = Column(DateTime)

    # Relationships
    client = relationship("Client", back_populates="programs")
    program = relationship("Program", back_populates="client_programs")
    assigned_via_message = relationship("Message")

    def __repr__(self) -> str:
        return f"<ClientProgram(id={self.id}, client_id={self.client_id}, program_id={self.program_id})>"

    def to_dict(self) -> dict:
        """Convert client program to dictionary for API responses."""
        return {
            "id": self.id,
            "client_id": self.client_id,
            "program_id": self.program_id,
            "assigned_at": self.assigned_at.isoformat() if self.assigned_at else None,
            "assigned_via_message_id": self.assigned_via_message_id,
            "status": self.status.value if self.status else None,
            "progress_notes": self.progress_notes,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }


class ConfigEntry(Base):
    """Config model - System configuration stored in database."""

    __tablename__ = "config"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    key = Column(String(255), unique=True, nullable=False)
    value = Column(JSON, nullable=False)
    description = Column(Text)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self) -> str:
        return f"<ConfigEntry(key={self.key})>"
