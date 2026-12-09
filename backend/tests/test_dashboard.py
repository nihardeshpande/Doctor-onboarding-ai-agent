"""Phase 6 — Dashboard data endpoint tests (/stats, /activity)."""
import uuid
from datetime import datetime, timedelta, timezone

import pytest

from app.database.session import get_db
from app.main import app
from app.models.communication_log import CommunicationLog
from app.models.doctor import Doctor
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


def _seed(db):
    """Seed two doctors, four logs, and two outreaches. Returns plain IDs."""
    registered = Doctor(
        name="Dr. Registered",
        email=f"{uuid.uuid4()}@example.com",
        registration_status="registered",
    )
    pending = Doctor(name="Dr. Pending", email=f"{uuid.uuid4()}@example.com")
    db.add_all([registered, pending])
    db.flush()

    now = datetime.now(timezone.utc)
    db.add_all(
        [
            # one delivered email, one failed email
            CommunicationLog(
                doctor_id=registered.id,
                status="sent",
                current_stage="email_sent",
                created_at=now - timedelta(minutes=4),
            ),
            CommunicationLog(
                doctor_id=pending.id,
                status="failed",
                current_stage="email_sent",
                error_message="SMTP timeout",
                created_at=now - timedelta(minutes=3),
            ),
            # a call that has received its webhook outcome
            CommunicationLog(
                doctor_id=pending.id,
                status="completed",
                current_stage="call_completed",
                channel="voice",
                outcome="registered",
                created_at=now - timedelta(minutes=2),
            ),
            # an in-flight call with no outcome yet (newest)
            CommunicationLog(
                doctor_id=pending.id,
                status="sent",
                current_stage="call_initiated",
                channel="voice",
                created_at=now - timedelta(minutes=1),
            ),
        ]
    )
    db.add_all(
        [
            # active outreach for the first doctor, terminal for the second
            Outreach(doctor_id=registered.id, status="pending", current_stage="started"),
            Outreach(
                doctor_id=pending.id, status="completed", current_stage="completed"
            ),
        ]
    )
    db.commit()
    return registered.id, pending.id


def test_stats_empty_database(client):
    r = client.get("/stats")
    assert r.status_code == 200
    assert r.json() == {
        "total_doctors": 0,
        "registered_doctors": 0,
        "awaiting_registration": 0,
        "emails_sent": 0,
        "calls_completed": 0,
        "active_outreach": 0,
    }


def test_stats_aggregates_database(client):
    _seed(_db())
    r = client.get("/stats")
    assert r.status_code == 200
    assert r.json() == {
        "total_doctors": 2,
        "registered_doctors": 1,
        "awaiting_registration": 1,
        "emails_sent": 1,  # failed email excluded
        "calls_completed": 1,  # call without outcome excluded
        "active_outreach": 1,  # terminal outreach excluded
    }


def test_activity_newest_first_with_doctor_names(client):
    _registered_id, pending_id = _seed(_db())
    r = client.get("/activity")
    assert r.status_code == 200
    events = r.json()
    assert len(events) == 4
    assert {e["doctor_name"] for e in events} == {"Dr. Registered", "Dr. Pending"}
    stages = [e["current_stage"] for e in events]
    assert stages == [
        "call_initiated",
        "call_completed",
        "email_sent",
        "email_sent",
    ]
    assert events[0]["doctor_id"] == str(pending_id)
    assert events[0]["channel"] == "voice"


def test_activity_filters_by_doctor(client):
    registered_id, _pending_id = _seed(_db())
    r = client.get("/activity", params={"doctor_id": str(registered_id)})
    assert r.status_code == 200
    events = r.json()
    assert len(events) == 1
    assert events[0]["doctor_id"] == str(registered_id)
    assert events[0]["status"] == "sent"


def test_activity_rejects_invalid_doctor_id(client):
    r = client.get("/activity", params={"doctor_id": "not-a-uuid"})
    assert r.status_code == 422
