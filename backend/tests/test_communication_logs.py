"""Phase 2 — Email Outreach tests.

Tests the send-email endpoint and communication log behavior.
Each test creates its own TestClient with a fresh in-memory SQLite DB
and mocked email service, so tests are fully isolated.
"""
import uuid

from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

import pytest
from unittest.mock import patch, MagicMock

from fastapi.testclient import TestClient


def _make_client(monkeypatch):
    """Create a TestClient with a fresh in-memory SQLite DB and mocked email service."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    from sqlalchemy.orm import sessionmaker
    from app.database.session import Base
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    from app.main import app
    from app.database.session import get_db as _get_db, Base
    app.dependency_overrides[_get_db] = override_get_db

    # Mock the email service using monkeypatch for auto-cleanup
    import app.services.email_service as es_mod

    def mock_get_email_service():
        mock_service = MagicMock()
        mock_service.send.return_value = {
            "status": "sent",
            "reference": "msg-123",
        }
        return mock_service

    monkeypatch.setattr(es_mod, "get_email_service", mock_get_email_service)

    return TestClient(app)


def _create_test_doctor(client, **kwargs):
    """Helper: create a test doctor via POST /doctors and return the ID."""
    payload = {
        "name": "Dr. Test",
        "email": "test@example.com",
        "city": "Mumbai",
        "specialization": "Cardiology",
    }
    payload.update(kwargs)
    r = client.post("/doctors", json=payload)
    assert r.status_code == 201, f"Failed to create doctor: {r.json()}"
    return r.json()["id"]


def test_send_email_invalid_uuid(monkeypatch):
    """FR-28: POST with invalid doctor ID format returns 422."""
    client = _make_client(monkeypatch)
    r = client.post("/doctors/invalid-uuid/send-email")
    assert r.status_code == 422
    assert "Invalid doctor ID format" in r.json()["detail"]


def test_send_email_doctor_not_found(monkeypatch):
    """FR-29: POST with non-existent doctor ID returns 404."""
    client = _make_client(monkeypatch)
    import uuid as uuid_mod
    r = client.post(f"/doctors/{uuid_mod.uuid4()}/send-email")
    assert r.status_code == 404
    assert r.json()["detail"] == "Doctor not found"


def test_send_email_idempotent(monkeypatch):
    """FR-27: Re-invoking send-email returns existing log without creating duplicate."""
    client = _make_client(monkeypatch)
    doctor_id = _create_test_doctor(client)

    # First call creates a log
    r1 = client.post(f"/doctors/{doctor_id}/send-email")
    assert r1.status_code == 201, f"Expected 201, got {r1.status_code}: {r1.json()}"
    log1_id = r1.json()["id"]

    # Second call returns the same log (idempotent)
    r2 = client.post(f"/doctors/{doctor_id}/send-email")
    assert r2.status_code == 200, f"Expected 200 (idempotent), got {r2.status_code}: {r2.json()}"
    assert r2.json()["id"] == log1_id, (
        f"Expected same log id, got {r2.json()['id']}"
    )


def test_send_email_idempotent_with_duplicate_doctor(monkeypatch):
    """FR-27: Multiple doctors have independent idempotency."""
    client = _make_client(monkeypatch)

    # Doctor 1
    doctor1_id = _create_test_doctor(client)
    r1_first = client.post(f"/doctors/{doctor1_id}/send-email")
    assert r1_first.status_code == 201
    log1_id = r1_first.json()["id"]

    r1_second = client.post(f"/doctors/{doctor1_id}/send-email")
    assert r1_second.status_code == 200
    assert r1_second.json()["id"] == log1_id

    # Doctor 2 - independent idempotency
    doctor2_id = _create_test_doctor(client)
    r2_first = client.post(f"/doctors/{doctor2_id}/send-email")
    assert r2_first.status_code == 201
    log2_id = r2_first.json()["id"]

    r2_second = client.post(f"/doctors/{doctor2_id}/send-email")
    assert r2_second.status_code == 200
    assert r2_second.json()["id"] == log2_id


def test_send_email_templates_rendered(monkeypatch):
    """FR-30: Email template includes doctor name and registration link."""
    client = _make_client(monkeypatch)
    doctor_id = _create_test_doctor(client, name="Dr. Personalized", email="personal@example.com")

    # Patch the email service within the test to verify template rendering
    import app.services.email_service as es_mod
    with patch("app.services.email_service.get_email_service") as mock_get:
        mock_service = MagicMock()
        mock_service.send.return_value = {
            "status": "sent",
            "reference": "msg-456",
        }
        mock_get.return_value = mock_service

    r = client.post(f"/doctors/{doctor_id}/send-email")
    assert r.status_code in (200, 201), f"Expected 200 or 201, got {r.status_code}: {r.json()}"

    # Verify the registration link contains the doctor's email
    send_kwargs = mock_service.send.call_args
    args = send_kwargs[0]  # positional args
    assert "personal@example.com" in args[0]  # to_email
    assert "register" in args[2]  # html_body contains registration link
    assert "Dr. Personalized" in args[2]  # html_body contains doctor name


def test_send_email_valid(monkeypatch):
    """FR-26: POST /doctors/{id}/send-email with valid UUID returns 201 and log."""
    client = _make_client(monkeypatch)
    doctor_id = _create_test_doctor(client, name="Dr. Test", email="test@example.com")

    r = client.post(f"/doctors/{doctor_id}/send-email")
    assert r.status_code == 201, f"Expected 201, got {r.status_code}: {r.json()}"
    body = r.json()
    assert body["status"] == "sent"
    assert body["provider_reference"] == "msg-123"
    assert body["current_stage"] == "email_sent"
    assert body["doctor_id"] == doctor_id