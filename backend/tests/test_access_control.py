"""Access control for write and outreach endpoints (spec 7.4/7.5).

When DASHBOARD_API_KEY is configured, mutating endpoints require a matching
X-API-Key header; reads stay open and the app is unrestricted when unset.
"""
from app.core.config import settings

DOCTOR = {"name": "Dr. Asha Rao", "email": "asha.rao@example.com"}
KEY = {"X-API-Key": "test-dashboard-key"}


def test_writes_open_when_key_not_configured(client):
    assert client.post("/doctors", json=DOCTOR).status_code == 201


def test_writes_rejected_without_matching_key(client, monkeypatch):
    monkeypatch.setattr(settings, "dashboard_api_key", "test-dashboard-key")

    assert client.post("/doctors", json=DOCTOR).status_code == 401
    assert client.post("/doctors", json=DOCTOR, headers={"X-API-Key": "wrong"}).status_code == 401
    assert client.post("/doctors", json=DOCTOR, headers=KEY).status_code == 201


def test_every_mutating_endpoint_is_protected(client, monkeypatch):
    monkeypatch.setattr(settings, "dashboard_api_key", "test-dashboard-key")
    doctor_id = client.post("/doctors", json=DOCTOR, headers=KEY).json()["id"]

    calls = [
        lambda: client.patch(f"/doctors/{doctor_id}", json={"city": "Pune"}),
        lambda: client.patch(
            f"/doctors/{doctor_id}/registration",
            json={"registration_status": "registered"},
        ),
        lambda: client.post(f"/doctors/{doctor_id}/send-email"),
        lambda: client.post(f"/outreach/{doctor_id}/start"),
    ]
    for call in calls:
        assert call().status_code == 401

    assert client.patch(
        f"/doctors/{doctor_id}/registration",
        json={"registration_status": "registered"},
        headers=KEY,
    ).status_code == 200
    assert client.post(f"/outreach/{doctor_id}/start", headers=KEY).status_code == 201
    assert client.post(f"/doctors/{doctor_id}/send-email", headers=KEY).status_code == 201


def test_reads_stay_open_when_key_configured(client, monkeypatch):
    monkeypatch.setattr(settings, "dashboard_api_key", "test-dashboard-key")

    assert client.get("/doctors").status_code == 200
    assert client.get("/stats").status_code == 200
