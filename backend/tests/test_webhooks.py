"""Phase 5 — Retell webhook endpoint tests (idempotency, opt-out, error cases)."""
import uuid

import pytest
from fastapi.testclient import TestClient

from app.database.session import get_db
from app.main import app
from app.models.doctor import Doctor
from app.models.communication_log import CommunicationLog
from app.models.outreach import Outreach
from tests.conftest import make_client


@pytest.fixture
def client():
    test_client = make_client()
    try:
        yield test_client
    finally:
        app.dependency_overrides.clear()


def _db():
    return next(app.dependency_overrides[get_db]())


def _seed(db, call_id: str, *, outreach=True, doctor_kwargs=None):
    """Create a doctor, an optional outreach, and a voice log carrying call_id."""
    doctor = Doctor(
        name="Dr. Call",
        email=f"{uuid.uuid4()}@example.com",
        phone="+15550001111",
        **(doctor_kwargs or {}),
    )
    db.add(doctor)
    db.flush()

    if outreach:
        db.add(
            Outreach(
                doctor_id=doctor.id,
                current_stage="initiate_call",
                status="pending",
                call_status="in_progress",
            )
        )
    log = CommunicationLog(
        doctor_id=doctor.id,
        status="sent",
        provider_reference=call_id,
        current_stage="call_initiated",
        channel="voice",
    )
    db.add(log)
    db.commit()
    db.refresh(doctor)
    db.refresh(log)
    return doctor, log


def _count_logs(db):
    return db.query(CommunicationLog).count()


def test_call_initiation_log_is_voice_channel(client):
    """The workflow's initiate_call row must be a voice log keyed by call_id."""
    doctor_id = client.post(
        "/doctors",
        json={
            "name": "Dr Voice",
            "email": f"{uuid.uuid4()}@example.com",
            "phone": "+15550001111",
        },
    ).json()["id"]
    created = client.post(f"/outreach/{doctor_id}/start")
    assert created.status_code == 201

    db = _db()
    try:
        log = (
            db.query(CommunicationLog)
            .filter(
                CommunicationLog.doctor_id == uuid.UUID(doctor_id),
                CommunicationLog.current_stage == "call_initiated",
            )
            .one()
        )
        assert log.channel == "voice"
        assert log.provider_reference.startswith("call-")

        # That exact reference must resolve through the webhook.
        response = client.post(
            "/webhooks/retell",
            json={"call_id": log.provider_reference, "status": "ended", "outcome": "interested"},
        )
        assert response.status_code == 200
    finally:
        db.close()


def test_second_outreach_does_not_overwrite_prior_call_id(client):
    """Each outreach run gets its own call log; earlier call IDs stay resolvable."""
    payload = {
        "name": "Dr Repeat",
        "email": f"{uuid.uuid4()}@example.com",
        "phone": "+15550001111",
    }
    doctor_id = client.post("/doctors", json=payload).json()["id"]

    first = client.post(f"/outreach/{doctor_id}/start")
    assert first.status_code == 201
    second = client.post(f"/outreach/{doctor_id}/start")
    assert second.status_code == 201

    db = _db()
    try:
        logs = (
            db.query(CommunicationLog)
            .filter(CommunicationLog.current_stage == "call_initiated")
            .order_by(CommunicationLog.created_at)
            .all()
        )
        assert len(logs) == 2
        first_call, second_call = logs[0].provider_reference, logs[1].provider_reference
        assert first_call and second_call and first_call != second_call
        for call_id in (first_call, second_call):
            assert client.post(
                "/webhooks/retell",
                json={"call_id": call_id, "status": "ended", "outcome": "completed"},
            ).status_code == 200
    finally:
        db.close()


def test_valid_webhook_processes_outcome(client):
    db = _db()
    try:
        doctor, log = _seed(db, "call-1")
        response = client.post(
            "/webhooks/retell",
            json={
                "call_id": "call-1",
                "status": "ended",
                "outcome": "interested",
                "transcript": "Great chat",
                "summary": "Doctor interested",
            },
        )
        assert response.status_code == 200
        assert response.json() == {"success": True}

        db.expire_all()
        refreshed = db.get(CommunicationLog, log.id)
        assert refreshed.outcome == "interested"
        assert refreshed.content_or_summary == "Doctor interested"
        assert refreshed.channel == "voice"
        doctor = db.get(Doctor, doctor.id)
        assert doctor.opted_out is False
        outreach = db.query(Outreach).one()
        assert outreach.call_status == "completed"
        assert outreach.call_outcome == "interested"
        assert outreach.completed_at is not None
    finally:
        db.close()


def test_duplicate_webhook_is_idempotent(client):
    db = _db()
    try:
        doctor, log = _seed(db, "call-2")
        payload = {"call_id": "call-2", "status": "ended", "outcome": "interested"}
        assert client.post("/webhooks/retell", json=payload).status_code == 200
        log_count = _count_logs(db)

        # Second event with a DIFFERENT outcome must not change the first result.
        payload["outcome"] = "not_interested"
        second = client.post("/webhooks/retell", json=payload)
        assert second.status_code == 200
        assert second.json() == {"success": True}
        assert _count_logs(db) == log_count

        db.expire_all()
        assert db.get(CommunicationLog, log.id).outcome == "interested"
        assert db.get(Doctor, doctor.id).opted_out is False
    finally:
        db.close()


def test_non_terminal_status_does_not_finalize(client):
    db = _db()
    try:
        _seed(db, "call-3")
        response = client.post(
            "/webhooks/retell", json={"call_id": "call-3", "status": "ongoing"}
        )
        assert response.status_code == 200
        db.expire_all()
        assert db.query(CommunicationLog).one().outcome is None
    finally:
        db.close()


def test_invalid_payload_returns_400(client):
    assert client.post("/webhooks/retell", json={"status": "ended"}).status_code == 400
    assert client.post("/webhooks/retell", json=[1, 2, 3]).status_code == 400


def test_invalid_outcome_returns_400(client):
    db = _db()
    try:
        _seed(db, "call-4")
        response = client.post(
            "/webhooks/retell",
            json={"call_id": "call-4", "status": "ended", "outcome": "bogus"},
        )
        assert response.status_code == 400
        assert "error" in response.json()
    finally:
        db.close()


def test_unknown_call_id_returns_404(client):
    response = client.post(
        "/webhooks/retell", json={"call_id": "call-missing", "status": "ended"}
    )
    assert response.status_code == 404
    assert response.json() == {"error": "Call not found"}


def test_call_without_outreach_returns_404(client):
    db = _db()
    try:
        _seed(db, "call-5", outreach=False)
        response = client.post(
            "/webhooks/retell", json={"call_id": "call-5", "status": "ended"}
        )
        assert response.status_code == 404
        assert response.json() == {"error": "No active workflow for this call"}
    finally:
        db.close()


@pytest.mark.parametrize("outcome", ["not_interested", "opted_out"])
def test_opt_out_outcome_sets_doctor_opted_out(client, outcome):
    db = _db()
    try:
        doctor, _ = _seed(db, f"call-{outcome}")
        response = client.post(
            "/webhooks/retell",
            json={"call_id": f"call-{outcome}", "status": "ended", "outcome": outcome},
        )
        assert response.status_code == 200
        db.expire_all()
        assert db.get(Doctor, doctor.id).opted_out is True
    finally:
        db.close()


def test_failed_call_outcome_marks_outreach_failed(client):
    db = _db()
    try:
        _seed(db, "call-6")
        client.post(
            "/webhooks/retell",
            json={"call_id": "call-6", "status": "error", "outcome": "failed"},
        )
        db.expire_all()
        outreach = db.query(Outreach).one()
        assert outreach.call_status == "failed"
        assert outreach.call_outcome == "failed"
    finally:
        db.close()


def test_webhook_secret_enforced_when_configured(client):
    from unittest.mock import patch

    from app.core.config import settings

    db = _db()
    try:
        _seed(db, "call-7")
        payload = {"call_id": "call-7", "status": "ended"}
        with patch.object(settings, "retell_webhook_secret", "s3cret"):
            assert client.post("/webhooks/retell", json=payload).status_code == 401
            ok = client.post(
                "/webhooks/retell", json=payload, headers={"X-Retell-Secret": "s3cret"}
            )
            assert ok.status_code == 200
    finally:
        db.close()
