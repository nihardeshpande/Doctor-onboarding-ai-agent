"""Pytest fixtures for backend tests.

Tests run in email demo mode unconditionally (credentials cleared before the app
imports), so the suite can never send real mail even when a developer `.env` has
Gmail credentials. A fresh in-memory SQLite database is installed per test.
"""
import os

# Must run before `app` is imported: settings are read at import time.
os.environ["EMAIL_PROVIDER"] = "smtp"
os.environ["SMTP_HOST"] = ""
os.environ["SMTP_USERNAME"] = ""
os.environ["SMTP_PASSWORD"] = ""
os.environ["EMAIL_API_KEY"] = ""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database.session import get_db, Base
from app.models import doctor, communication_log  # noqa: F401  (register models)

# Phase 0 quarantine: tests for phases that have not landed yet.
# Remove a glob from this list when its phase is implemented.
collect_ignore_glob = ["test_workflow.py"]


def make_client() -> TestClient:
    """Create a TestClient backed by a fresh in-memory SQLite database."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


@pytest.fixture
def client():
    test_client = make_client()
    try:
        yield test_client
    finally:
        app.dependency_overrides.clear()
