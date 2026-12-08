"""Database session management for the Doctor Outreach Agent API."""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for all database models."""


engine = create_engine(
    "sqlite:///./app.db",
    connect_args={"check_same_thread": False},
)


def get_session_local():
    """Get a session factory bound to the engine."""
    return sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db():
    """Dependency that yields a database session."""
    session = get_session_local()()
    try:
        yield session
    finally:
        session.close()