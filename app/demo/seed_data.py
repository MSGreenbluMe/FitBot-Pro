"""
Seed data for FitBot demo.

Creates sample clients and programs for demonstration.
"""

from datetime import datetime, timedelta
from typing import List

from app.database import db
from app.models import (
    Client,
    ClientProgram,
    FitnessLevel,
    Message,
    MessageDirection,
    MessageIntent,
    Program,
    ProgramGoal,
    ProgramStatus,
    ProgramType,
)
from app.utils.logger import get_logger

logger = get_logger("seed_data")


def seed_demo_data() -> dict:
    """
    Seed the database with demo data.

    Returns:
        Dictionary with counts of created records
    """
    logger.info("Seeding demo data...")

    with db.session_scope() as session:
        # Check if data already exists
        existing_clients = session.query(Client).count()
        if existing_clients > 0:
            logger.info("Demo data already exists, skipping seed")
            return {"clients": 0, "programs": 0, "messages": 0}

        # Create programs
        programs = create_demo_programs(session)
        logger.info(f"Created {len(programs)} demo programs")

        # Create clients
        clients = create_demo_clients(session)
        logger.info(f"Created {len(clients)} demo clients")

        # Create sample message history
        messages = create_demo_messages(session, clients)
        logger.info(f"Created {len(messages)} demo messages")

    return {
        "clients": len(clients),
        "programs": len(programs),
        "messages": len(messages),
    }


def create_demo_programs(session) -> List[Program]:
    """Create demo training programs."""
    programs = [
        Program(
            name="4-týždňový program na chudnutie",
            type=ProgramType.WORKOUT,
            fitness_level=FitnessLevel.BEGINNER,
            goal=ProgramGoal.LOSE_WEIGHT,
            description="Ideálny program pre začiatočníkov, ktorí chcú schudnúť. "
                        "3x týždenne, kombinácia kardio a silového tréningu.",
            file_path="fat_loss_beginner_4week.pdf",
            duration_weeks=4,
            tags=["chudnutie", "začiatočník", "kardio"],
            is_active=True,
        ),
        Program(
            name="Budovanie svalov - Začiatočník",
            type=ProgramType.WORKOUT,
            fitness_level=FitnessLevel.BEGINNER,
            goal=ProgramGoal.BUILD_MUSCLE,
            description="Základný program na budovanie svalovej hmoty. "
                        "Full-body tréning 3x týždenne.",
            file_path="muscle_building_beginner.pdf",
            duration_weeks=8,
            tags=["svaly", "začiatočník", "full-body"],
            is_active=True,
        ),
        Program(
            name="Budovanie svalov - Pokročilý",
            type=ProgramType.WORKOUT,
            fitness_level=FitnessLevel.INTERMEDIATE,
            goal=ProgramGoal.BUILD_MUSCLE,
            description="Push/Pull/Legs split pre pokročilých. "
                        "6x týždenne, vysoký objem.",
            file_path="muscle_building_advanced.pdf",
            duration_weeks=12,
            tags=["svaly", "pokročilý", "split"],
            is_active=True,
        ),
        Program(
            name="Kondičný program",
            type=ProgramType.WORKOUT,
            fitness_level=FitnessLevel.BEGINNER,
            goal=ProgramGoal.ENDURANCE,
            description="Program zameraný na zlepšenie kardio kondície. "
                        "Mix behu, plávania a HIIT.",
            file_path="endurance_program.pdf",
            duration_weeks=6,
            tags=["kondícia", "kardio", "HIIT"],
            is_active=True,
        ),
        Program(
            name="Jedálniček na chudnutie",
            type=ProgramType.NUTRITION,
            fitness_level=FitnessLevel.BEGINNER,
            goal=ProgramGoal.LOSE_WEIGHT,
            description="Kalorický deficit s dostatkom bielkovín. "
                        "Jednoduché recepty, meal prep friendly.",
            file_path="nutrition_fat_loss.pdf",
            duration_weeks=4,
            tags=["strava", "chudnutie", "recepty"],
            is_active=True,
        ),
        Program(
            name="Jedálniček na nábor hmoty",
            type=ProgramType.NUTRITION,
            fitness_level=FitnessLevel.INTERMEDIATE,
            goal=ProgramGoal.BUILD_MUSCLE,
            description="Vysokoproteinový jedálniček s kalorický prebytkom. "
                        "Ideálny pre budovanie svalov.",
            file_path="nutrition_muscle_building.pdf",
            duration_weeks=8,
            tags=["strava", "svaly", "proteín"],
            is_active=True,
        ),
    ]

    for program in programs:
        session.add(program)

    session.flush()
    return programs


def create_demo_clients(session) -> List[Client]:
    """Create demo clients."""
    clients = [
        Client(
            email="jana.kovacova@example.com",
            name="Jana Kováčová",
            phone="+421 900 111 222",
            weight_kg=65,
            height_cm=168,
            age=32,
            fitness_level=FitnessLevel.INTERMEDIATE,
            goals=["build_muscle"],
            status="active",
            tier="standard",
            started_date=datetime.utcnow() - timedelta(days=60),
            last_contact=datetime.utcnow() - timedelta(days=2),
            notes="Pravidelná klientka, tréning 3x týždenne. Cieľ: nabrať svaly.",
        ),
        Client(
            email="martin.horvath@example.com",
            name="Martin Horváth",
            phone="+421 900 333 444",
            weight_kg=88,
            height_cm=182,
            age=28,
            fitness_level=FitnessLevel.BEGINNER,
            goals=["lose_weight", "endurance"],
            status="active",
            tier="basic",
            started_date=datetime.utcnow() - timedelta(days=30),
            last_contact=datetime.utcnow() - timedelta(days=1),
            notes="Začiatočník, motivovaný. Pozor na kolená.",
        ),
        Client(
            email="zuzana.tothova@example.com",
            name="Zuzana Tóthová",
            phone="+421 900 555 666",
            weight_kg=72,
            height_cm=165,
            age=45,
            fitness_level=FitnessLevel.BEGINNER,
            goals=["lose_weight", "maintain"],
            status="active",
            tier="premium",
            started_date=datetime.utcnow() - timedelta(days=14),
            last_contact=datetime.utcnow() - timedelta(hours=12),
            notes="Premium klientka. Už zhodila 2kg, veľmi spokojná.",
        ),
    ]

    for client in clients:
        session.add(client)

    session.flush()
    return clients


def create_demo_messages(session, clients: List[Client]) -> List[Message]:
    """Create demo message history."""
    messages = []

    # Jana's conversation
    jana = next(c for c in clients if "jana" in c.email)
    messages.extend([
        Message(
            client_id=jana.id,
            direction=MessageDirection.INBOUND,
            subject="Chcem začať trénovať",
            body="Ahoj, chcela by som začať trénovať a nabrať svalovú hmotu. Môžeš mi pomôcť?",
            intent=MessageIntent.NEW_CLIENT,
            received_at=datetime.utcnow() - timedelta(days=60),
        ),
        Message(
            client_id=jana.id,
            direction=MessageDirection.OUTBOUND,
            subject="Re: Chcem začať trénovať",
            body="Ahoj Jana! Teší ma že si sa ozvala. Rád ti pomôžem s budovaním svalov...",
            intent=MessageIntent.NEW_CLIENT,
            ai_generated=True,
            ai_model_used="gemini-1.5-flash",
            sent_at=datetime.utcnow() - timedelta(days=60, hours=-4),
        ),
    ])

    # Martin's conversation
    martin = next(c for c in clients if "martin" in c.email)
    messages.extend([
        Message(
            client_id=martin.id,
            direction=MessageDirection.INBOUND,
            subject="Nový klient",
            body="Dobrý deň, chcel by som začať cvičiť. Som úplný začiatočník.",
            intent=MessageIntent.NEW_CLIENT,
            received_at=datetime.utcnow() - timedelta(days=30),
        ),
        Message(
            client_id=martin.id,
            direction=MessageDirection.OUTBOUND,
            subject="Re: Nový klient",
            body="Ahoj Martin! Vitaj. Rád ťa budem sprevádzať na ceste k lepšej forme...",
            intent=MessageIntent.NEW_CLIENT,
            ai_generated=True,
            ai_model_used="gemini-1.5-flash",
            sent_at=datetime.utcnow() - timedelta(days=30, hours=-3),
        ),
    ])

    # Zuzana's conversation
    zuzana = next(c for c in clients if "zuzana" in c.email)
    messages.extend([
        Message(
            client_id=zuzana.id,
            direction=MessageDirection.INBOUND,
            subject="Chcem schudnúť",
            body="Ahoj, mám 45 rokov a chcela by som schudnúť. Vieš mi pomôcť?",
            intent=MessageIntent.NEW_CLIENT,
            received_at=datetime.utcnow() - timedelta(days=14),
        ),
        Message(
            client_id=zuzana.id,
            direction=MessageDirection.OUTBOUND,
            subject="Re: Chcem schudnúť",
            body="Ahoj Zuzana! Určite ti pomôžem. Schudnutie je absolútne dosiahnuteľné...",
            intent=MessageIntent.NEW_CLIENT,
            ai_generated=True,
            ai_model_used="gemini-1.5-flash",
            sent_at=datetime.utcnow() - timedelta(days=14, hours=-5),
        ),
        Message(
            client_id=zuzana.id,
            direction=MessageDirection.INBOUND,
            subject="Super, idem do toho!",
            body="Super, ďakujem za program! Hneď začínam.",
            intent=MessageIntent.FEEDBACK,
            received_at=datetime.utcnow() - timedelta(days=13),
        ),
    ])

    for message in messages:
        session.add(message)

    session.flush()
    return messages


def clear_demo_data():
    """Clear all demo data from database."""
    logger.info("Clearing demo data...")

    with db.session_scope() as session:
        session.query(ClientProgram).delete()
        session.query(Message).delete()
        session.query(Client).delete()
        session.query(Program).delete()

    logger.info("Demo data cleared")
