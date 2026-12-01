"""Phase 1 — Backend Foundation API tests."""
import uuid

from app.models.doctor import Doctor


def test_health_endpoint(client):
    """FR-4: GET /health returns 200 with {"status":"ok"}."""
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_create_doctor_valid(client):
    """FR-6: POST /doctors with valid data returns 201 and defaults."""
    r = client.post(
        "/doctors",
        json={
            "name": "Dr. Alice Smith",
            "email": "alice.smith@example.com",
            "city": "Mumbai",
            "specialization": "Pediatrics",
        },
    )
    assert r.status_code == 201
    doc = r.json()
    assert doc["name"] == "Dr. Alice Smith"
    assert doc["email"] == "alice.smith@example.com"
    assert doc["registration_status"] == "not_registered"
    assert doc["opted_out"] is False
    uuid.UUID(doc["id"])  # raises if not a valid UUID


def test_create_doctor_duplicate_email(client):
    """FR-6: POST with a duplicate email returns 422."""
    payload = {"name": "Dr. Bob", "email": "bob@example.com"}
    assert client.post("/doctors", json=payload).status_code == 201
    assert client.post("/doctors", json=payload).status_code == 422


def test_create_doctor_missing_name(client):
    """FR-6: POST with missing name returns 422."""
    assert client.post("/doctors", json={"email": "a@b.com"}).status_code == 422


def test_create_doctor_invalid_email(client):
    """FR-6: POST with invalid email format returns 422."""
    r = client.post("/doctors", json={"name": "X", "email": "not-an-email"})
    assert r.status_code == 422


def test_list_doctors_empty(client):
    """FR-5: GET /doctors returns 200 and an empty list when no records."""
    r = client.get("/doctors")
    assert r.status_code == 200
    assert r.json() == []


def test_list_doctors_filter_by_registration_status(client):
    """FR-5: GET /doctors filters by registration_status."""
    client.post(
        "/doctors",
        json={"name": "Dr. Reg", "email": "reg@example.com", "registration_status": "registered"},
    )
    client.post("/doctors", json={"name": "Dr. NotReg", "email": "notreg@example.com"})

    r = client.get("/doctors", params={"registration_status": "registered"})
    assert r.status_code == 200
    names = [d["name"] for d in r.json()]
    assert names == ["Dr. Reg"]


def test_list_doctors_filter_by_opted_out(client):
    """FR-5: GET /doctors filters by opted_out."""
    client.post("/doctors", json={"name": "Dr. Out", "email": "out@example.com", "opted_out": True})
    client.post("/doctors", json={"name": "Dr. In", "email": "in@example.com"})

    r = client.get("/doctors", params={"opted_out": "true"})
    assert r.status_code == 200
    names = [d["name"] for d in r.json()]
    assert names == ["Dr. Out"]


def test_get_doctor_found(client):
    """FR-7: GET /doctors/{id} returns 200 for an existing doctor."""
    created = client.post("/doctors", json={"name": "Dr. View", "email": "view@example.com"}).json()
    r = client.get(f"/doctors/{created['id']}")
    assert r.status_code == 200
    assert r.json()["name"] == "Dr. View"


def test_get_doctor_not_found(client):
    """FR-7: GET /doctors/{id} returns 404 for a non-existent doctor."""
    r = client.get("/doctors/00000000-0000-0000-0000-000000000000")
    assert r.status_code == 404
    assert r.json()["detail"] == "Doctor not found"


def test_update_doctor_partial(client):
    """FR-8: PATCH /doctors/{id} updates only provided fields."""
    created = client.post(
        "/doctors",
        json={"name": "Dr. Patch", "email": "patch@example.com", "city": "Pune"},
    ).json()
    r = client.patch(f"/doctors/{created['id']}", json={"city": "Delhi"})
    assert r.status_code == 200
    body = r.json()
    assert body["city"] == "Delhi"
    assert body["name"] == "Dr. Patch"  # untouched
    assert body["email"] == "patch@example.com"  # untouched


def test_update_doctor_not_found(client):
    """FR-8: PATCH on a non-existent doctor returns 404."""
    r = client.patch("/doctors/00000000-0000-0000-0000-000000000000", json={"city": "X"})
    assert r.status_code == 404


def test_update_doctor_invalid_field(client):
    """FR-8: PATCH with an unknown field returns 422."""
    created = client.post("/doctors", json={"name": "Dr. Bad", "email": "bad@example.com"}).json()
    r = client.patch(f"/doctors/{created['id']}", json={"invalid_field": "X"})
    assert r.status_code == 422


def test_update_doctor_duplicate_email(client):
    """FR-8: PATCH changing email to an existing one returns 422."""
    client.post("/doctors", json={"name": "Dr. One", "email": "one@example.com"})
    second = client.post("/doctors", json={"name": "Dr. Two", "email": "two@example.com"}).json()
    r = client.patch(f"/doctors/{second['id']}", json={"email": "one@example.com"})
    assert r.status_code == 422
