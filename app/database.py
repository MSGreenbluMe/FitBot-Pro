"""
Database connection and session management for FitBot.

Provides SQLAlchemy engine and session factory with support
for both SQLite and PostgreSQL backends.
"""

import os
from contextlib import contextmanager
from pathlib import Path
from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import config
from app.models import Base


class Database:
    """Database connection manager."""

    _instance = None
    _engine = None
    _SessionLocal = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialize()
        return cls._instance

    def _initialize(self) -> None:
        """Initialize database engine and session factory."""
        database_url = self._get_database_url()

        # Create engine with appropriate settings
        if config.database_type == "sqlite":
            self._engine = create_engine(
                database_url,
                connect_args={"check_same_thread": False},
                echo=config.environment == "development",
            )
        else:
            self._engine = create_engine(
                database_url,
                pool_pre_ping=True,
                pool_size=5,
                max_overflow=10,
                echo=config.environment == "development",
            )

        self._SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self._engine,
        )

    def _get_database_url(self) -> str:
        """Construct database URL from configuration."""
        if config.database_type == "sqlite":
            # Ensure database directory exists
            db_path = Path(config.database_path)
            db_path.parent.mkdir(parents=True, exist_ok=True)

            return f"sqlite:///{db_path}"
        else:
            # PostgreSQL
            host = config.get("database.host", "localhost")
            port = config.get("database.port", 5432)
            name = config.get("database.name", "fitbot")
            user = config.get("database.user", "fitbot_user")
            password = os.getenv("DB_PASSWORD", "")

            return f"postgresql://{user}:{password}@{host}:{port}/{name}"

    @property
    def engine(self):
        """Get the database engine."""
        return self._engine

    def create_tables(self) -> None:
        """Create all tables in the database."""
        Base.metadata.create_all(bind=self._engine)

    def drop_tables(self) -> None:
        """Drop all tables in the database (use with caution!)."""
        Base.metadata.drop_all(bind=self._engine)

    def get_session(self) -> Session:
        """Get a new database session."""
        return self._SessionLocal()

    @contextmanager
    def session_scope(self) -> Generator[Session, None, None]:
        """
        Provide a transactional scope around a series of operations.

        Usage:
            with db.session_scope() as session:
                session.add(client)
                session.commit()
        """
        session = self._SessionLocal()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()


# Global database instance
db = Database()


def get_db() -> Generator[Session, None, None]:
    """
    Dependency for FastAPI/Flask to get database session.

    Usage in FastAPI:
        @app.get("/clients")
        def get_clients(db: Session = Depends(get_db)):
            return db.query(Client).all()
    """
    session = db.get_session()
    try:
        yield session
    finally:
        session.close()


def init_db() -> None:
    """Initialize the database (create tables)."""
    db.create_tables()
