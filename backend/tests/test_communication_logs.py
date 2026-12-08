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

from app.main import app
from app.database.session import get_db, Base
from app.models.doctor import Doctor
from app.models.communication_log import CommunicationLog


def _make_client():
    """Create a TestClient with a fresh in-memory SQLite DB and mocked email service."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    from sqlalchemy.orm import sessionmaker
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    # Mock the email service so tests don't actually send mail. The patcher must
    # stay active for the whole test, not just this function's scope.
    patcher = patch("app.api.routes.communication_logs.get_email_service")
    mock_get = patcher.start()
    mock_service = MagicMock()
    mock_service.send.return_value = {
        "status": "sent",
        "reference": "msg-123",
    }
    mock_get.return_value = mock_service

    client = TestClient(app)
    client.mock_email_service = mock_service
    return client


def _create_test_doctor(client, **kwargs):
    """Helper: create a test doctor via POST /doctors and return the ID."""
    payload = {
        "name": "Dr. Test",
        "email": f"{uuid.uuid4()}@example.com",
        "city": "Mumbai",
        "specialization": "Cardiology",
    }
    payload.update(kwargs)
    r = client.post("/doctors", json=payload)
    assert r.status_code == 201, f"Failed to create doctor: {r.json()}"
    return r.json()["id"]


def test_send_email_invalid_uuid():
    """FR-28: POST with invalid doctor ID format returns 422."""
    client = _make_client()
    r = client.post("/doctors/invalid-uuid/send-email")
    assert r.status_code == 422
    assert "Invalid doctor ID format" in r.json()["detail"]


def test_send_email_doctor_not_found():
    """FR-29: POST with non-existent doctor ID returns 404."""
    client = _make_client()
    import uuid as uuid_mod
    r = client.post(f"/doctors/{uuid_mod.uuid4()}/send-email")
    assert r.status_code == 404
    assert r.json()["detail"] == "Doctor not found"


def test_send_email_idempotent():
    """FR-27: Re-invoking send-email returns existing log without creating duplicate."""
    client = _make_client()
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


def test_send_email_idempotent_with_duplicate_doctor():
    """FR-27: Multiple doctors have independent idempotency."""
    client = _make_client()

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


def test_send_email_templates_rendered():
    """FR-30: Email template includes doctor name and registration link."""
    client = _make_client()
    doctor_id = _create_test_doctor(client, name="Dr. Personalized", email="personal@example.com")

    with patch("app.api.routes.communication_logs.get_email_service") as mock_get:
        mock_service = MagicMock()
        mock_service.send.return_value = {
            "status": "sent",
            "reference": "msg-456",
        }
        mock_get.return_value = mock_service

    r = client.post(f"/doctors/{doctor_id}/send-email")
    assert r.status_code in (200, 201), f"Expected 200 or 201, got {r.status_code}: {r.json()}"

    # Verify the registration link contains the doctor's email
    mock_service = client.mock_email_service
    send_kwargs = mock_service.send.call_args
    args = send_kwargs[0] or ()  # positional args
    kwargs = send_kwargs[1] or {}
    to_email = kwargs.get("to_email", args[0] if args else None)
    html_body = kwargs.get("html_body", args[2] if len(args) > 2 else None)
    assert "personal@example.com" in to_email  # to_email
    assert "register" in html_body  # html_body contains registration link
    assert "Dr. Personalized" in html_body  # html_body contains doctor name


def test_send_email_provider_failure_logged():
    """FR-4: A provider failure is recorded as a failed log, not a 500."""
    client = _make_client()
    client.mock_email_service.send.return_value = {
        "status": "failed",
        "reference": None,
        "detail": "SMTP server unreachable",
    }
    doctor_id = _create_test_doctor(client)

    r = client.post(f"/doctors/{doctor_id}/send-email")
    assert r.status_code == 201, f"Expected 201, got {r.status_code}: {r.json()}"
    body = r.json()
    assert body["status"] == "failed"
    assert body["error_message"] == "SMTP server unreachable"


def test_send_email_opted_out_is_not_sent():
    """Edge case: opted-out doctor gets a failed log and no send."""
    client = _make_client()
    doctor_id = _create_test_doctor(client, opted_out=True)

    r = client.post(f"/doctors/{doctor_id}/send-email")
    assert r.status_code == 201, f"Expected 201, got {r.status_code}: {r.json()}"
    assert r.json()["status"] == "failed"
    assert "opted out" in r.json()["error_message"]
    client.mock_email_service.send.assert_not_called()


def test_send_email_valid():
    """FR-26: POST /doctors/{id}/send-email with valid UUID returns 201 and log."""
    client = _make_client()
    doctor_id = _create_test_doctor(client, name="Dr. Test", email="test@example.com")

    r = client.post(f"/doctors/{doctor_id}/send-email")
    assert r.status_code == 201, f"Expected 201, got {r.status_code}: {r.json()}"
    body = r.json()
    assert body["status"] == "sent"
    assert body["provider_reference"] == "msg-123"
    assert body["current_stage"] == "email_sent"
    assert body["doctor_id"] == doctor_id
