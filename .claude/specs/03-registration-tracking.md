# 03 Registration Tracking

**Branch:** `feature/registration-tracking`

**Phase:** 3 — Registration Tracking

---

## Feature Overview

- **Feature number:** 03
- **Feature name:** Registration Tracking
- **Purpose:** Implement a mock registration system that allows the application to determine whether a doctor has registered on the healthcare platform. This phase simulates the registration status of a doctor without implementing a complete registration platform.
- **Problem statement:** The email outreach (Phase 2) can send invitation emails to doctors, but there is no way to track whether those doctors have actually registered. Without registration tracking, the workflow cannot decide whether to proceed to voice follow-up or mark the outreach as complete. Registration tracking must be simple, reliable, and persist in the database.
- **Expected outcome:** A `PATCH /doctors/{id}/registration` endpoint that updates a doctor's `registration_status` field, with the status persisting in the database. Registered doctors are excluded from voice follow-ups in Phase 5. The mock registration system uses the existing `registration_status` field in the Doctors table with `registered` and `not_registered` states.

---

## Scope

### Included functionality

- `registration_status` field in the Doctors table with `registered` and `not_registered` states
- Default newly created doctors to `not_registered`
- `PATCH /doctors/{id}/registration` endpoint to update registration status
- Registration service that checks and updates registration status
- Workflow safety: registered doctors are excluded from voice follow-ups
- All credentials and status from environment variables and database only; no external service dependencies

### Excluded functionality

- Complete registration platform (e.g., doctor self-registration portal)
- Real patient verification or identity confirmation
- Backend API for a patient-facing registration page
- LangGraph workflow orchestration (Phase 4)
- Retell AI voice integration (Phase 5)
- Dashboard display (Phase 6)
- Provider API keys or real service credentials
- Email delivery changes (Phase 2 already handles this)

### Constraints

- Use the existing `registration_status` column in the Doctors table (no new tables)
- Support only `registered` and `not_registered` status values
- Default newly created doctors to `not_registered`
- All status changes persist in the SQLite/PostgreSQL database
- No hardcoded API keys or credentials
- Status changes are visible via the API and in database queries

---

## User Stories

| US-1 | As a developer, I want to update a doctor's registration status via the API so I can mark doctors as registered after they sign up. |
|------|--------------------------------------------------------------------------------------------------------------------------|
| **Acceptance criteria** | `PATCH /doctors/{id}/registration` returns 200 with the updated doctor object, including the new `registration_status`. Returns 404 when doctor_id does not exist. |

| US-2 | As a developer, I want newly created doctors to default to `not_registered` so the workflow knows they haven't registered yet. |
|------|--------------------------------------------------------------------------------------------------------------------------|
| **Acceptance criteria** | Creating a doctor via POST `/doctors` returns `registration_status = "not_registered"` in the response. |

| US-3 | As a developer, I want to check which doctors are registered so I can exclude them from voice follow-ups. |
|------|--------------------------------------------------------------------------------------------------------------------------|
| **Acceptance criteria** | `GET /doctors?registration_status=registered` returns only doctors where `registration_status = 'registered'`. |

| US-4 | As a developer, I want repeated registration status updates to be safe so I don't accidentally overwrite important state. |
|------|--------------------------------------------------------------------------------------------------------------------------|
| **Acceptance criteria** | Updating a doctor's registration status to the same value it already has still returns 200 without errors, but does not create duplicate state. |

---

## Functional Requirements

| FR-1 | **Registration status field**<br>The Doctors table must have a `registration_status` field that supports `registered` and `not_registered` values. New doctors default to `not_registered`. |
|------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **Test** | Model can create a doctor with `registration_status = "not_registered"` by default; can update to `"registered"`. |

| FR-2 | **PATCH /doctors/{id}/registration endpoint**<br>The endpoint must accept a doctor ID and a `registration_status` field, update the database, and return the updated doctor object. |
|------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **Test** | Returns 200 with updated doctor when valid `registration_status` provided and doctor exists; returns 404 when doctor not found. |

| FR-3 | **Registration status filtering**<br>The `GET /doctors` endpoint must support filtering by `registration_status` query parameter. |
|------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **Test** | `GET /doctors?registration_status=registered` returns only registered doctors; `GET /doctors?registration_status=not_registered` returns only unregistered doctors. |

| FR-4 | **Opted-out doctors can have their registration status updated**<br>The registration endpoint should allow updating registration status for opted-out doctors as well. |
|------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **Test** | PATCH `/doctors/{id}/registration` works for doctors with `opted_out = True`. |

---

## Non-Functional Requirements

| Category | Requirement |
|----------|-------------|
| **Performance** | Registration status update under 200ms. |
| **Security** | Input validation on all endpoints. Registration status can only be `registered` or `not_registered`. No credential exposure. |
| **Reliability** | Status changes persist in the database after restart. No memory leaks from unbound sessions. |
| **Maintainability** | Follow existing project conventions (from main spec and 01-backend-foundation). All code in `backend/app/`. Clear separation of models, routes, and services. |
| **Accessibility** | N/A (backend-only feature). Frontend accessibility will follow in later phases. |

---

## User Flow

```text
1. Developer or workflow invokes PATCH /doctors/{id}/registration
2. Backend looks up the doctor by ID; returns 404 if not found
3. Backend validates the registration_status value (must be "registered" or "not_registered")
4. Backend updates the doctor's registration_status field in the database
5. API returns the updated doctor object with the new registration_status
6. Workflow (Phase 4+) can now check registration status to decide next steps:
   - If registered: mark outreach completed, no voice follow-up needed
   - If not_registered: proceed toward voice follow-up
```

---

## UI/UX Requirements

N/A for this phase (backend-only feature). The registration status is a field on the Doctor model that the frontend will display. Any API response formats should be consistent with what the frontend expects, but no frontend work is included here.

Follow existing design conventions from the main spec — API responses use consistent JSON schemas; registration status values are simple strings (`"registered"` or `"not_registered"`) that the frontend can easily display as badges or tags.

---

## Backend Requirements

### Routes and Endpoints

| Method | Endpoint | Purpose | Auth |
|--------|----------|---------|------|
| PATCH | `/doctors/{id}/registration` | Update a doctor's registration status | None (public for local dev) |

### Business Logic

- Doctor lookup by UUID; return 404 if not found
- Validate that `registration_status` is either `"registered"` or `"not_registered"`; return 422 if invalid
- Update the doctor's `registration_status` field in the database
- Preserve all other doctor fields (name, email, phone, etc.)
- Default newly created doctors to `registration_status = "not_registered"` (already handled by model default)
- On successful update: return 200 with the updated doctor object
- Error responses include a `detail` field with a human-readable message

### Validation

- `doctor_id`: must be a valid UUID and correspond to an existing doctor record
- `registration_status`: required, must be one of `["registered", "not_registered"]`
- No other request body parameters required

### Error Handling

- 404: Doctor not found
- 422: Invalid `registration_status` value (must be "registered" or "not_registered"); or invalid `doctor_id` format
- 500: Internal server errors should return a generic error message, not raw tracebacks
- All error responses include a `detail` field with a human-readable message

### Error Responses

| Status | Response |
|--------|----------|
| 404 | `{"detail": "Doctor not found"}` |
| 422 | `{"detail": "Invalid registration status"}`, or `{"detail": "Invalid doctor ID format"}`, or `{"detail": "Doctor not found"}` |
| 500 | `{"detail": "Internal server error"}` |

---

## Database Requirements

### Affected Tables

Only the existing `doctors` table from Phase 1 is affected. No new tables are needed in this phase.

### Doctors Table Updates

The `registration_status` column already exists from Phase 1 with these properties:

- Type: String (VARCHAR), length 32
- Not null
- Default: `"not_registered"`
- Indexed for filtering

No column alterations are needed—the column is already part of the Phase 1 model.

### Relationships

- No new relationships in Phase 3. The existing `doctors` table relationships remain unchanged.

### Constraints and Indexes

- `registration_status` index already exists from Phase 1 (used for filtering doctors by registration state)
- No new constraints needed

### Migration Requirements

- No migration needed—the `registration_status` column already exists from Phase 1
- If the column needs to be added later, create an Alembic migration that adds the `registration_status` column to the `doctors` table
- Migration must be reversible (downgrade removes the `registration_status` column)

---

## API Contract

### PATCH `/doctors/{id}/registration`

| Field | Description |
|-------|-------------|
| **HTTP method** | PATCH |
| **Endpoint** | `/doctors/{id}/registration` |
| **Authentication** | None (public, for local development) |
| **Path parameters** | `id`: UUID string of the doctor |
| **Request payload** | ```json { "registration_status": "string" }``` — must be `"registered"` or `"not_registered"` |
| **Response** | Updated doctor object |
| **Status code** | 200 if found and updated<br>404 if not found<br>422 if `registration_status` is not "registered" or "not_registered", or if `id` is not a valid UUID |
| **Error responses** | 404: `{"detail": "Doctor not found"}`<br>422: `{"detail": "Invalid registration status"}`, or `{"detail": "Invalid doctor ID format"}` |

### Response Schema (Updated Doctor Object)

Same as the GET `/doctors/{id}` response (see Phase 1 API Contract), now with the updated `registration_status` field:

```json
{
  "id": "string (UUID)",
  "name": "string",
  "email": "string",
  "phone": "string" (nullable),
  "city": "string" (nullable),
  "specialization": "string" (nullable),
  "registration_status": "string",
  "opted_out": boolean,
  "created_at": "ISO 8601 datetime string",
  "updated_at": "ISO 8601 datetime string"
}
```

---

## Edge Cases

| Scenario | Expected Behavior |
|----------|-------------------|
| Update registration status to `"registered"` | 200 with updated doctor object; `registration_status` set to `"registered"` |
| Update registration status to `"not_registered"` | 200 with updated doctor object; `registration_status` set to `"not_registered"` |
| Update registration status to invalid value (e.g., `"pending"`) | 422 `{"detail": "Invalid registration status"}` |
| Update registration status for non-existent doctor | 404 `{"detail": "Doctor not found"}` |
| Doctor is opted out | 200 with updated doctor object; registration status can still be updated |
| GET /doctors?registration_status=registered | Returns only doctors where `registration_status = 'registered'` |
| GET /doctors?registration_status=not_registered | Returns only doctors where `registration_status = 'not_registered'` |
| Update status when it's already that value | 200 with the same doctor object; no error, simply confirms the status |

---

## Security Considerations

| Risk | Mitigation |
|------|------------|
| **Input validation bypass** | Pydantic validates all incoming JSON. `registration_status` is constrained to enum values only. Never trust client input. |
| **Mass assignment** | PATCH endpoint only updates the `registration_status` field. No risk of unintended field updates from other attributes. |
| **Error detail leakage** | Avoid leaking SQL or internal details in error messages. Use generic user-facing messages in API responses; real details are captured in logs for developer debugging only. |
| **No authentication in Phase 3** | Authentication will be added in later phases (Phase 7 deployment). For now, the API is open for local development only. Consider adding rate limiting or API key validation before production deployment. |
| **Registration status exposure** | `registration_status` is a public field on the doctor model, visible in all API responses. No redaction needed for Phase 3; future phases may restrict visibility. |

---

## Testing Requirements

### Unit Tests

- Test model create operations with `registration_status = "not_registered"` default
- Test model update: change `registration_status` from `"not_registered"` to `"registered"`
- Test endpoint: `PATCH /doctors/{id}/registration` with valid input
- Test endpoint: `PATCH /doctors/{id}/registration` invalid UUID
- Test endpoint: `PATCH /doctors/{id}/registration` doctor not found
- Test endpoint: `PATCH /doctors/{id}/registration` invalid `registration_status` value
- Test `GET /doctors?registration_status=registered` filtering
- Test `GET /doctors?registration_status=not_registered` filtering

### Integration Tests

- Test full startup sequence (FastAPI + SQLAlchemy) with registration status
- Test database persistence of registration status across app restarts
- Test seed script respects `registration_status` defaults

### API Tests

- `PATCH /doctors/{id}/registration` with valid doctor ID returns 200 and updated doctor
- `PATCH /doctors/{id}/registration` with invalid UUID returns 422
- `PATCH /doctors/{id}/registration` with non-existent doctor returns 404
- `PATCH /doctors/{id}/registration` with invalid `registration_status` returns 422
- `GET /doctors?registration_status=registered` returns only registered doctors
- `GET /doctors?registration_status=not_registered` returns only unregistered doctors

### Edge Case Tests

- Doctor is opted out → registration status can still be updated
- Registration status updated multiple times → each update persists correctly
- Filter by registration status returns correct subset of doctors
- Update status to same value it already has → returns 200 without error

### Test Configuration

- Use SQLite `./app.db` for all tests (never PostgreSQL in test suite)
- Use `pytest` with `httpx.AsyncClient` or `TestClient` for API tests
- Use `factory_boy` or similar for test data generation
- No external provider integrations in automated tests — this is a mock system

---

## Implementation Plan

### Phase 3.1: Registration Endpoint (2-3 hours)

- [ ] Create `backend/app/api/routes/registration.py` with route for `PATCH /doctors/{id}/registration`
- [ ] Implement `PATCH /doctors/{id}/registration` endpoint
- [ ] Doctor lookup by UUID, validation of `registration_status` value
- [ ] Update doctor's `registration_status` in the database
- [ ] Return updated doctor object
- **Verification:** `PATCH /doctors/{id}/registration` returns 200 with updated doctor; 404 for missing doctor; 422 for invalid status

### Phase 3.2: Tests (2-3 hours)

- [ ] Create `tests/test_registration.py` for registration endpoint tests
- [ ] Create `tests/test_registration_filter.py` for registration status filtering tests
- [ ] Run `pytest` suite; all tests must pass
- **Verification:** `pytest` returns zero failures

### Phase 3.3: Documentation and Handoff (1 hour)

- [ ] Update the spec with the registration API contract
- [ ] Ensure no credentials are committed
- **Verification:** Spec is consistent; `git status` shows no unexpected files

---

## Acceptance Criteria

- [ ] `PATCH /doctors/{id}/registration` returns 200 with the updated doctor object
- [ ] `registration_status` can be set to `"registered"` or `"not_registered"`
- [ ] `PATCH /doctors/{id}/registration` returns 404 when doctor not found
- [ ] `PATCH /doctors/{id}/registration` returns 422 when `registration_status` is invalid
- [ ] `GET /doctors?registration_status=registered` returns only registered doctors
- [ ] `GET /doctors?registration_status=not_registered` returns only unregistered doctors
- [ ] Newly created doctors default to `registration_status = "not_registered"`
- [ ] Registration status persists in the database after app restart
- [ ] Invalid `doctor_id` format returns 422
- [ ] All new tests pass (`pytest` returns zero failures)
- [ ] No hardcoded API keys or credentials in the codebase
- [ ] `.env.example` is consistent with new requirements (no changes needed — uses existing columns)

---

## Dependencies

Phase 1 — Backend Foundation (doctors table, APIs, model already implemented)

Phase 2 — Email Outreach (communication logs, email service; not strictly required but workflow will use registration status alongside email status)

---

## Security Considerations (Summary)

- Input validation constrains `registration_status` to exactly `["registered", "not_registered"]`
- PATCH endpoint uses only the path `id` and body `registration_status` — no mass assignment risk
- All error responses use generic `detail` messages; real details are logged internally
- No authentication required for local development; will be added in Phase 7
- Registration status is visible in API responses but contains no sensitive PII beyond what's already in the doctor record