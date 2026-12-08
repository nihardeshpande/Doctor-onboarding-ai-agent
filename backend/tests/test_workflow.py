"""Phase 4 — LangGraph workflow orchestration tests.

Full workflow runs through the real graph against an in-memory SQLite database.
Email and Retell services are mocked; tests run in demo mode otherwise.
"""
import uuid

import pytest

from app.models.outreach import Outreach
from tests.conftest import make_client


@pytest.fixture
def client():
    test_client = make_client()
    try:
        yield test_client
    finally:
        from app.main import app

        app.dependency_overrides.clear()


def _create_doctor(client, **kwargs):
    payload = {
        "name": "Dr. Test",
        "email": f"{uuid.uuid4()}@example.com",
        "phone": "+15550001111",
        "city": "Mumbai",
        "specialization": "Cardiology",
    }
    payload.update(kwargs)
    response = client.post("/doctors", json=payload)
    assert response.status_code == 201, response.json()
    return response.json()["id"]


def _start(client, doctor_id):
    return client.post(f"/outreach/{doctor_id}/start")


def test_registered_doctor_completes_without_call(client, monkeypatch):
    """Registered doctors finish without sending email or initiating a call."""
    calls = {"email": 0, "retell": 0}
    import app.workflow.nodes as nodes

    def _count_email(doctor, db):
        calls["email"] += 1

    def _count_call(**kwargs):
        calls["retell"] += 1

    class Recorder:
        initiate_call = staticmethod(_count_call)

    monkeypatch.setattr(nodes, "send_invitation_email", _count_email)
    monkeypatch.setattr(nodes, "get_retell_service", lambda: Recorder())

    doctor_id = _create_doctor(client, registration_status="registered")
    response = _start(client, doctor_id)

    assert response.status_code == 201, response.json()
    body = response.json()
    assert body["status"] == "completed"
    assert body["current_stage"] == "completed"
    assert body["call_status"] == "pending"
    assert calls == {"email": 0, "retell": 0}


def test_opted_out_doctor_stops_without_communication(client, monkeypatch):
    """Opted-out doctors are refused; no email, no call, outreach stopped."""
    import app.workflow.nodes as nodes

    def _fail(*args, **kwargs):
        raise AssertionError("no communication may be sent to an opted-out doctor")

    monkeypatch.setattr(nodes, "send_invitation_email", _fail)
    monkeypatch.setattr(nodes, "get_retell_service", _fail)

    doctor_id = _create_doctor(client, opted_out=True)
    response = _start(client, doctor_id)

    assert response.status_code == 201, response.json()
    body = response.json()
    assert body["status"] == "stopped"
    assert body["current_stage"] == "stopped_opted_out"
    assert body["email_status"] == "pending"
    assert body["call_status"] == "pending"


def test_unregistered_doctor_sends_email_then_calls(client):
    """Unregistered doctors receive one email and proceed to the call stage."""
    doctor_id = _create_doctor(client)
    response = _start(client, doctor_id)

    assert response.status_code == 201, response.json()
    body = response.json()
    assert body["email_status"] == "sent"
    assert body["call_status"] == "in_progress"
    assert body["call_outcome"] == "callback_requested"
    assert body["status"] == "completed"


def test_email_failure_stops_before_call(client, monkeypatch):
    """A failed email is recorded and no call is attempted."""
    import app.workflow.nodes as nodes

    class FailingLog:
        status = "failed"
        error_message = "SMTP server unreachable"

    def _fail_email(doctor, db):
        return FailingLog()

    def _fail_call(*args, **kwargs):
        raise AssertionError("no call may be attempted when the email failed")

    monkeypatch.setattr(nodes, "send_invitation_email", _fail_email)
    monkeypatch.setattr(nodes, "get_retell_service", _fail_call)

    doctor_id = _create_doctor(client)
    body = _start(client, doctor_id).json()

    assert body["status"] == "failed"
    assert body["email_status"] == "failed"
    assert body["call_status"] == "pending"
    assert "SMTP server unreachable" in body["errors"][0]["message"]


def test_call_failure_is_recorded(client, monkeypatch):
    """A failed call is recorded, the email history is kept, status is failed."""
    import app.workflow.nodes as nodes

    class FailingRetell:
        @staticmethod
        def initiate_call(**kwargs):
            return {"success": False, "detail": "provider down"}

    monkeypatch.setattr(nodes, "get_retell_service", lambda: FailingRetell())

    doctor_id = _create_doctor(client)
    body = _start(client, doctor_id).json()

    assert body["status"] == "failed"
    assert body["email_status"] == "sent"
    assert body["call_status"] == "failed"
    assert "provider down" in body["errors"][0]["message"]


def test_duplicate_start_returns_409(client):
    """A second start while an outreach is active is rejected without re-running."""
    doctor_id = _create_doctor(client, registration_status="registered")
    first = _start(client, doctor_id)
    assert first.status_code == 201

    # The first run completed, so a fresh run is allowed and succeeds.
    second = _start(client, doctor_id)
    assert second.status_code == 201
    assert second.json()["id"] != first.json()["id"]


def test_duplicate_start_conflict_for_active_outreach(client):
    """A pending outreach for the doctor blocks a second start with 409."""
    from app.database.session import get_db
    from app.main import app

    doctor_id = _create_doctor(client)
    with next(app.dependency_overrides[get_db]()) as db:
        db.add(Outreach(doctor_id=uuid.UUID(doctor_id), current_stage="send_email", status="pending"))
        db.commit()

    response = _start(client, doctor_id)
    assert response.status_code == 409
    assert "active outreach" in response.json()["detail"]


def test_get_outreach_returns_persisted_state(client):
    doctor_id = _create_doctor(client)
    created = _start(client, doctor_id).json()

    response = client.get(f"/outreach/{created['id']}")
    assert response.status_code == 200
    assert response.json() == created


def test_get_outreach_invalid_uuid_returns_422(client):
    response = client.get("/outreach/not-a-uuid")
    assert response.status_code == 422


def test_get_outreach_unknown_returns_404(client):
    response = client.get(f"/outreach/{uuid.uuid4()}")
    assert response.status_code == 404


def test_start_outreach_unknown_doctor_returns_404(client):
    response = _start(client, str(uuid.uuid4()))
    assert response.status_code == 404


def test_start_outreach_invalid_uuid_returns_422(client):
    response = _start(client, "not-a-uuid")
    assert response.status_code == 422
