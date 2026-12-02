"""Phase 3 — Registration Tracking tests.

Tests the registration status update endpoint and filtering.
Each test creates its own TestClient with a fresh in-memory SQLite DB,
so tests are fully isolated.
"""
import uuid

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database.session import get_db, Base


def _make_client():
    """Create a TestClient with a fresh in-memory SQLite DB."""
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


def test_update_registration_valid_registered():
    """FR-2: PATCH /doctors/{id}/registration with valid 'registered' returns 200."""
    client = _make_client()
    doctor_id = _create_test_doctor(client)

    r = client.patch(
        f"/doctors/{doctor_id}/registration",
        json={"registration_status": "registered"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["registration_status"] == "registered"
    assert body["id"] == doctor_id
    assert body["name"] == "Dr. Test"


def test_update_registration_valid_not_registered():
    """FR-2: PATCH /doctors/{id}/registration with valid 'not_registered' returns 200."""
    client = _make_client()
    # Create doctor as registered first
    doctor_id = _create_test_doctor(client, registration_status="registered")

    r = client.patch(
        f"/doctors/{doctor_id}/registration",
        json={"registration_status": "not_registered"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["registration_status"] == "not_registered"
    assert body["id"] == doctor_id


def test_update_registration_invalid_uuid():
    """FR-2: PATCH with invalid doctor ID format returns 422."""
    client = _make_client()
    r = client.patch(
        "/doctors/invalid-uuid/registration",
        json={"registration_status": "registered"},
    )
    assert r.status_code == 422
    # FastAPI returns a validation error for invalid UUID format
    detail = r.json()["detail"]
    # Handle both string and list formats
    if isinstance(detail, str):
        assert "Invalid" in detail or "doctor ID" in detail.lower()
    else:
        # List of validation errors
        assert any("UUID" in str(err) or "doctor" in str(err).lower() for err in detail)


def test_update_registration_doctor_not_found():
    """FR-2: PATCH with non-existent doctor ID returns 404."""
    client = _make_client()
    r = client.patch(
        f"/doctors/{uuid.uuid4()}/registration",
        json={"registration_status": "registered"},
    )
    assert r.status_code == 404
    assert r.json()["detail"] == "Doctor not found"


def test_update_registration_invalid_status():
    """FR-2: PATCH with invalid registration_status returns 422."""
    client = _make_client()
    doctor_id = _create_test_doctor(client)

    r = client.patch(
        f"/doctors/{doctor_id}/registration",
        json={"registration_status": "pending"},
    )
    assert r.status_code == 422
    assert "Invalid registration status" in r.json()["detail"]


def test_update_registration_idempotent():
    """FR-4: Updating to the same value is idempotent (returns 200)."""
    client = _make_client()
    doctor_id = _create_test_doctor(client)

    # First update to registered
    r1 = client.patch(
        f"/doctors/{doctor_id}/registration",
        json={"registration_status": "registered"},
    )
    assert r1.status_code == 200
    assert r1.json()["registration_status"] == "registered"

    # Second update to registered (same value)
    r2 = client.patch(
        f"/doctors/{doctor_id}/registration",
        json={"registration_status": "registered"},
    )
    assert r2.status_code == 200
    assert r2.json()["registration_status"] == "registered"
    assert r2.json()["id"] == r1.json()["id"]


def test_update_registration_opted_out_doctor():
    """FR-4: Opted-out doctors can have their registration status updated."""
    client = _make_client()
    doctor_id = _create_test_doctor(client, opted_out=True)

    r = client.patch(
        f"/doctors/{doctor_id}/registration",
        json={"registration_status": "registered"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["registration_status"] == "registered"
    assert body["opted_out"] is True


def test_filter_doctors_by_registration_status_registered():
    """FR-3: GET /doctors?registration_status=registered returns only registered doctors."""
    client = _make_client()
    client.post(
        "/doctors",
        json={
            "name": "Dr. Registered",
            "email": "reg@example.com",
            "registration_status": "registered",
        },
    )
    client.post(
        "/doctors",
        json={
            "name": "Dr. Not Registered",
            "email": "notreg@example.com",
            "registration_status": "not_registered",
        },
    )

    r = client.get("/doctors", params={"registration_status": "registered"})
    assert r.status_code == 200
    doctors = r.json()
    assert len(doctors) == 1
    assert doctors[0]["name"] == "Dr. Registered"
    assert doctors[0]["registration_status"] == "registered"


def test_filter_doctors_by_registration_status_not_registered():
    """FR-3: GET /doctors?registration_status=not_registered returns only unregistered doctors."""
    client = _make_client()
    client.post(
        "/doctors",
        json={
            "name": "Dr. Registered",
            "email": "reg@example.com",
            "registration_status": "registered",
        },
    )
    client.post(
        "/doctors",
        json={
            "name": "Dr. Not Registered",
            "email": "notreg@example.com",
            "registration_status": "not_registered",
        },
    )

    r = client.get("/doctors", params={"registration_status": "not_registered"})
    assert r.status_code == 200
    doctors = r.json()
    assert len(doctors) == 1
    assert doctors[0]["name"] == "Dr. Not Registered"
    assert doctors[0]["registration_status"] == "not_registered"


def test_default_registration_status_not_registered():
    """FR-1: Newly created doctors default to 'not_registered'."""
    client = _make_client()
    r = client.post("/doctors", json={"name": "Dr. Default", "email": "default@example.com"})
    assert r.status_code == 201
    assert r.json()["registration_status"] == "not_registered"


def test_update_registration_persists_across_queries():
    """Registration status persists in the database."""
    client = _make_client()
    doctor_id = _create_test_doctor(client)

    # Update to registered
    client.patch(
        f"/doctors/{doctor_id}/registration",
        json={"registration_status": "registered"},
    )

    # Query again
    r = client.get(f"/doctors/{doctor_id}")
    assert r.status_code == 200
    assert r.json()["registration_status"] == "registered"