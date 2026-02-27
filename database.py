"""
database.py — SQLAlchemy models and session management
Stores analysis job records with status tracking.
"""

import uuid
from datetime import datetime

from sqlalchemy import create_engine, Column, String, Text, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker

# SQLite — no extra server needed, file stored at ./analyses.db
DATABASE_URL = "sqlite:///./analyses.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},  # needed for SQLite + FastAPI threading
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Analysis(Base):
    """Represents a single financial document analysis job."""
    __tablename__ = "analyses"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    status = Column(String, default="pending")   # pending | processing | completed | failed
    query = Column(Text, nullable=False)
    filename = Column(String, nullable=True)
    result = Column(Text, nullable=True)          # Full analysis output when completed
    error = Column(Text, nullable=True)           # Error message if failed
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


def create_tables():
    """Create all DB tables if they don't exist yet."""
    Base.metadata.create_all(bind=engine)


def get_db():
    """FastAPI dependency — yields a DB session and closes it after the request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
