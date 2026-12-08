"""Pytest fixtures for Phase 1 backend tests.

Each test gets a fresh in-memory SQLite database with the app's get_db
dependency overridden, so tests are fully isolated from one another.
"""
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
collect_ignore_glob = ["test_communication_logs.py", "test_workflow.py"]


@pytest.fixture
def client():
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
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()
        engine.dispose()
