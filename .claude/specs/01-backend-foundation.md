# 01 Backend Foundation

**Branch:** `feature/backend-foundation`

**Phase:** 1 — Backend Foundation

---

## Feature Overview

- **Feature number:** 01
- **Feature name:** Backend Foundation
- **Purpose:** Establish the backend infrastructure, database connection, initial data models, and basic doctor management APIs required for all subsequent phases.
- **Problem statement:** There is no backend infrastructure yet. No API routes, no database, no way to persist or retrieve doctor records. Every subsequent phase (email outreach, registration tracking, voice integration, dashboard) depends on a functioning backend foundation.
- **Expected outcome:** A working FastAPI application with SQLAlchemy ORM, SQLite for local development, a Doctors table with proper constraints, and CRUD APIs for doctor records. All tests pass.

---

## Scope

### Included functionality

- FastAPI application setup with environment configuration
- SQLAlchemy configuration with SQLite (local) and PostgreSQL (deployment) support
- Doctors table model with UUID primary key, required fields, and constraints
- API routes: GET `/health`, GET `/doctors`, POST `/doctors`, GET `/doctors/{id}`, PATCH `/doctors/{id}`
- Seed script for synthetic doctor records with duplicate prevention
- Consistent error handling and validation
- CORS configuration for local frontend development

### Excluded functionality

- Email delivery (Phase 2)
- Registration status tracking (Phase 3)
- LangGraph workflow orchestration (Phase 4)
- Retell AI voice integration (Phase 5)
- Frontend dashboard (Phase 6+)
- Provider API keys or real email/voice services

### Constraints

- SQLite for local development, PostgreSQL for deployment
- UUID4 primary keys for all records (including doctors)
- No hardcoded API keys or credentials
- All secrets from environment variables
- Tests must pass before considering the phase done

---

## User Stories

| US-1 | As a developer, I want to start the FastAPI backend locally so I can test the API. |
|------|-----------------------------------------------------------------------------------|
| **Acceptance criteria** | `uvicorn app.main:app --reload` starts successfully without errors. |

| US-2 | As a developer, I want to create a doctor record via the API. |
|------|---------------------------------------------------------------|
| **Acceptance criteria** | POST `/doctors` with valid JSON returns 201 and the created doctor object. |

| US-3 | As a developer, I want to list all doctor records via the API. |
|------|--------------------------------------------------------------|
| **Acceptance criteria** | GET `/doctors` returns 200 with a list of doctor objects. |

| US-4 | As a developer, I want to view a specific doctor's details. |
|------|-----------------------------------------------------------|
| **Acceptance criteria** | GET `/doctors/{id}` returns 200 for an existing doctor, 404 for a non-existent one. |

| US-5 | As a developer, I want to update a doctor's details. |
|------|-----------------------------------------------------|
| **Acceptance criteria** | PATCH `/doctors/{id}` with valid JSON returns 200 and the updated doctor. Returns 404 for non-existent doctor. |

| US-6 | As a developer, I want to seed the database with synthetic doctors. |
|------|-------------------------------------------------------------------|
| **Acceptance criteria** | Seed script inserts records without duplicates on re-run. Uses fictional data. |

---

## Functional Requirements

| FR-1 | **FastAPI application**<br>The application must be a FastAPI instance configured via environment variables (`APP_ENV`, `DEBUG`). |
|------|--------------------------------------------------------------------------------------------------------------------------|
| **Test** | `pytest test_health_endpoint.py -v` passes. |

| FR-2 | **SQLAlchemy setup**<br>SQLAlchemy must be configured with the database URL from the environment. SQLite `./app.db` for local development; PostgreSQL URL for deployment. |
|------|----------------------------------------------------------------------------------------------------------------------------------|
| **Test** | Database tables are created on app startup (via `Base.metadata.create_all`). |

| FR-3 | **Doctors table model**<br>The Doctors table must have: `id` (UUID4, primary key), `name` (String, not null), `email` (String, not null, unique), `phone` (String, nullable), `city` (String, nullable), `specialization` (String, nullable), `registration_status` (String, default `"not_registered"`), `opted_out` (Boolean, default `False`), `created_at` (DateTime, default now), `updated_at` (DateTime, default now, onupdate now). |
|------|----------------------------------------------------------------------------------------------------------------------------------|
| **Test** | Model can create, retrieve, update, and delete records via SQLAlchemy. |

| FR-4 | **GET `/health`**<br>Return JSON `{"status": "ok"}` with HTTP 200. |
|------|------------------------------------------------------------------|
| **Test** | `curl http://localhost:8000/health` returns 200 and `{"status":"ok"}`. |

| FR-5 | **GET `/doctors`**<br>List all doctors. Accept optional query params for filtering. |
|------|--------------------------------------------------------------------------------|
| **Test** | Returns 200 with `[]` when no doctors exist; returns created doctors after seeding. |

| FR-6 | **POST `/doctors`**<br>Create a doctor. Validate that `name` and `email` are present and email is unique. |
|------|--------------------------------------------------------------------------------|
| **Test** | Returns 201 with created doctor on valid input. Returns 422 with validation errors on missing `name` or non-unique `email`. |

| FR-7 | **GET `/doctors/{id}`**<br>Retrieve a single doctor by UUID. |
|------|----------------------------------------------------------|
| **Test** | Returns 200 with doctor object when found; returns 404 with error detail when not found. |

| FR-8 | **PATCH `/doctors/{id}`**<br>Update a doctor's fields patch-wise. |
|------|--------------------------------------------------------------|
| **Test** | Returns 200 with updated doctor when found and valid data; returns 404 when not found; returns 422 for invalid field names. |

---

## Non-Functional Requirements

| Category | Requirement |
|----------|-------------|
| **Performance** | Startup time under 5 seconds. API response under 200ms for single-record queries. |
| **Security** | Never expose credentials in responses. Input validation on all endpoints. Email uniqueness enforced at DB level. |
| **Reliability** | Database operations persist after restart. No memory leaks from unbound sessions. |
| **Maintainability** | Follow existing project conventions (from main spec). All code in `backend/app/`. Clear separation of models, routes, and services. |
| **Accessibility** | N/A (backend-only foundation). Frontend accessibility will follow in later phases. |

---

## User Flow

```text
1. Developer starts the application: `uvicorn app.main:app --reload`
2. Backend initializes FastAPI + SQLAlchemy with SQLite
3. Database tables are created (Doctors, Outreach, CommunicationLogs)
4. Developer uses API tools (curl, httpie, or test script) to:
   a. Create doctor records via POST /doctors
   b. List doctors via GET /doctors
   c. View/update doctor details via GET/PATCH /doctors/{id}
5. Seed script can populate synthetic records for development
6. All operations are verified via API responses and database state
```

---

## UI/UX Requirements

N/A for this phase (backend foundation only). Frontend UI will be addressed in Phase 6 (Dashboard). Any API response formats should be consistent with what the frontend expects, but no frontend work is included here.

---

## Backend Requirements

### Routes and Endpoints

| Method | Endpoint | Purpose | Auth |
|--------|----------|---------|------|
| GET | `/health` | Check backend health | None |
| GET | `/doctors` | List doctors | None |
| POST | `/doctors` | Create a doctor | None |
| GET | `/doctors/{id}` | Get doctor details | None |
| PATCH | `/doctors/{id}` | Update doctor details | None |

### Business Logic

- Doctor creation must validate `name` (non-empty string) and `email` (valid email format, unique across all doctors).
- New doctors default to `registration_status = "not_registered"` and `opted_out = False`.
- `created_at` and `updated_at` are managed by the database/model defaults.
- Email uniqueness is enforced both at the application layer (query check) and database level (unique constraint).

### Validation

- `name`: required, min 1 character
- `email`: required, valid email format, unique
- `phone`: optional, any format accepted
- `city`: optional
- `specialization`: optional
- `registration_status`: optional, defaults to `"not_registered"` on creation
- `opted_out`: optional, defaults to `False`

### Error Handling

- 404: Doctor not found (for GET/PATCH by ID)
- 422: Validation errors (missing required fields, invalid format, duplicate email)
- 500: Internal server errors should return a generic error message, not raw tracebacks
- All error responses include a `detail` field with a human-readable message

---

## Database Requirements

### Affected Tables

Only one new table in this phase: **Doctors**

### Doctors Table Schema

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | UUID | Primary key, default `gen_random_uuid()` | Unique identifier for the doctor |
| `name` | String (VARCHAR) | Not null, indexed | Doctor's full name |
| `email` | String (VARCHAR) | Not null, unique, indexed | Doctor's email address (must be unique) |
| `phone` | String (VARCHAR) | Nullable | Doctor's phone number |
| `city` | String (VARCHAR) | Nullable | Doctor's city |
| `specialization` | String (VARCHAR) | Nullable | Medical specialization |
| `registration_status` | String (VARCHAR) | Not null, default `"not_registered"` | `registered` or `not_registered` |
| `opted_out` | Boolean | Not null, default `False` | Whether the doctor has opted out of communication |
| `created_at` | DateTime | Not null, default `now()` | Creation timestamp |
| `updated_at` | DateTime | Not null, default `now()`, onupdate `now()` | Last update timestamp |

### Relationships

- No foreign key relationships in Phase 1. Future phases (Outreach, CommunicationLogs) will reference `doctor_id` as FK to `doctors.id`.

### Constraints and Indexes

- `email` UNIQUE constraint (database-enforced)
- Index on `email` for lookup performance
- Index on `registration_status` for filtering doctors by registration state
- Index on `opted_out` for excluding opted-out doctors from workflows

### Migration Requirements

- Create initial migration using Alembic (or equivalent) that creates the `doctors` table.
- Migration must be reversible (downgrade drops the `doctors` table).
- No data migration needed (fresh table).
- Migration script stored in `backend/migrations/`.

---

## API Contract

### GET `/health`

| Field | Description |
|-------|-------------|
| **HTTP method** | GET |
| **Endpoint** | `/health` |
| **Authentication** | None (public) |
| **Response** | `{"status": "ok"}` |
| **Status code** | 200 |
| **Error responses** | None expected for healthy system |

### GET `/doctors`

| Field | Description |
|-------|-------------|
| **HTTP method** | GET |
| **Endpoint** | `/doctors` |
| **Authentication** | None (public) |
| **Query parameters** | - `registration_status`: Filter by `registered` or `not_registered`<br>- `opted_out`: Filter by `true` or `false`<br>- `specialization`: Filter by specialization string |
| **Response** | Array of doctor objects (see Response Schema below) |
| **Status code** | 200 |
| **Error responses** | None expected |

### POST `/doctors`

| Field | Description |
|-------|-------------|
| **HTTP method** | POST |
| **Endpoint** | `/doctors` |
| **Authentication** | None (public) |
| **Request payload** | ```json { "name": "string", "email": "string", "phone": "string" (nullable), "city": "string" (nullable), "specialization": "string" (nullable), "registration_status": "string" (optional, default "not_registered"), "opted_out": boolean (optional, default false) } ``` |
| **Response** | Created doctor object |
| **Status code** | 201 |
| **Error responses** | 422 - Validation error with `detail` describing the issue (missing name, invalid email format, duplicate email) |

### GET `/doctors/{id}`

| Field | Description |
|-------|-------------|
| **HTTP method** | GET |
| **Endpoint** | `/doctors/{id}` |
| **Authentication** | None (public) |
| **Path parameters** | `id`: UUID string of the doctor |
| **Response** | Single doctor object |
| **Status code** | 200 if found, 404 if not found |
| **Error responses** | 404: `{"detail": "Doctor not found"}` |

### PATCH `/doctors/{id}`

| Field | Description |
|-------|-------------|
| **HTTP method** | PATCH |
| **Endpoint** | `/doctors/{id}` |
| **Authentication** | None (public) |
| **Path parameters** | `id`: UUID string of the doctor |
| **Request payload** | Partial doctor fields to update (only provided fields are updated) |
| **Response** | Updated doctor object |
| **Status code** | 200 if found and updated, 404 if not found, 422 if invalid field names provided |
| **Error responses** | 404: `{"detail": "Doctor not found"}`<br>422: `{"detail": "Invalid update fields"}` |

### Response Schema (Doctor Object)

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
| Create doctor with missing `name` | 422 Validation error: `name` is required |
| Create doctor with missing `email` | 422 Validation error: `email` is required |
| Create doctor with invalid email format (e.g., `not-an-email`) | 422 Validation error: invalid email format |
| Create doctor with duplicate email | 422 Validation error: email already registered |
| GET `/doctors/{id}` with non-existent ID | 404 `{"detail": "Doctor not found"}` |
| PATCH `/doctors/{id}` with non-existent ID | 404 `{"detail": "Doctor not found"}` |
| PATCH `/doctors/{id}` with invalid field name (e.g., `invalid_field`) | 422 Validation error: `invalid_field` is not a valid doctor field |
| List doctors with no records in database | 200 with empty array `[]` |
| List doctors filtered by `registration_status=registered` | Returns only doctors where `registration_status = 'registered'` |
| List doctors filtered by `opted_out=true` | Returns only doctors where `opted_out = True` |

---

## Security Considerations

| Risk | Mitigation |
|------|------------|
| **Input validation bypass** | Pydantic models validate all incoming JSON. Never trust client input. |
| **Email exposure** | Email is stored as required field but is part of the public API. No redaction needed for Phase 1; future phases may restrict email visibility. |
| **Duplicate email** | Unique constraint at DB level + application-layer check before insert. |
| **Mass assignment** | PATCH endpoint only updates fields explicitly provided in the request body. Unknown fields are ignored/rejected. |
| **Error detail leakage** | Avoid leaking SQL or internal details in error messages. Use generic user-friendly messages. |
| **No authentication in Phase 1** | Authentication will be added in later phases (Phase 7 deployment). For now, the API is open for local development only. |

---

## Testing Requirements

### Unit Tests

- Test each endpoint independently.
- Test model create/read/update/delete operations.
- Test validation edge cases (missing fields, invalid email, duplicate email).
- Test error responses (404, 422).

### Integration Tests

- Test the full startup sequence (FastAPI + SQLAlchemy).
- Test database persistence across app restarts.
- Test seed script runs without duplicates.

### API Tests

- `GET /health` returns 200 with `{"status":"ok"}`.
- `POST /doctors` with valid data returns 201.
- `POST /doctors` with missing `name` returns 422.
- `POST /doctors` with duplicate email returns 422.
- `GET /doctors` returns 200 with list (possibly empty).
- `GET /doctors/{id}` returns 200 for existing, 404 for non-existing.
- `PATCH /doctors/{id}` returns 200 for valid update, 404 for missing, 422 for invalid fields.

### Edge Case Tests

- Create then retrieve the same doctor.
- List doctors filtered by registration status.
- List doctors filtered by opted-out status.
- Update only some fields via PATCH (partial update).

### Test Configuration

- Use SQLite `./app.db` for all tests (never PostgreSQL in test suite).
- Use `pytest` with `httpx.AsyncClient` or `TestClient` for API tests.
- Use `factory_boy` or similar for test data generation.
- No external provider integrations (email, Retell) in tests — mock or skip.

---

## Implementation Plan

### Phase 1.1: FastAPI Application Setup (1-2 hours)

- [ ] Create `backend/app/main.py` with FastAPI instance
- [ ] Add environment variable configuration (`APP_ENV`, `DEBUG`)
- [ ] Add CORS middleware for local frontend development (`localhost:3000`)
- [ ] Add global exception handler for consistent error responses
- [ ] Add health-check endpoint `GET /health`
- **Verification:** `uvicorn app.main:app --reload` starts without errors; `GET /health` returns 200

### Phase 1.2: SQLAlchemy Database Configuration (1-2 hours)

- [ ] Create `backend/app/database.py` with engine and session manager
- [ ] Configure SQLite `./app.db` for local development
- [ ] Configure PostgreSQL URL from environment for deployment
- [ ] Create `Base` class from `sqlalchemy.ext.declarative`
- [ ] Add startup event to create tables via `Base.metadata.create_all`
- **Verification:** Database tables exist after app startup; can CRUD via SQLAlchemy

### Phase 1.3: Doctors Model (2-3 hours)

- [ ] Create `backend/app/models/doctor.py` with UUID4 primary key
- [ ] Define all fields per schema in Database Requirements section
- [ ] Add timestamps (`created_at`, `updated_at`) with auto-now/add
- [ ] Add relationships if needed (none in Phase 1)
- **Verification:** Model can be imported; `Base.metadata.create_all` creates the `doctors` table

### Phase 1.4: Doctor Routes and Endpoints (3-4 hours)

- [ ] Create `backend/app/api/routes/doctors.py` with all 5 routes
- [ ] Implement Pydantic schemas for request validation (CreateDoctor, UpdateDoctor)
- [ ] Implement `GET /health`, `GET /doctors`, `POST /doctors`, `GET /doctors/{id}`, `PATCH /doctors/{id}`
- [ ] Add path parameter validation (UUID format)
- [ ] Add query parameter filtering (registration_status, opted_out, specialization)
- **Verification:** All 5 endpoints return correct status codes and response shapes

### Phase 1.5: Seed Script (1-2 hours)

- [ ] Create `backend/scripts/seed_doctors.py` with synthetic data
- [ ] Use UUID4 for IDs, fictional names/emails
- [ ] Check for existing records before inserting (prevent duplicates)
- [ ] Run via `python -m backend.scripts.seed_doctors`
- **Verification:** Script inserts records; re-running does not create duplicates

### Phase 1.6: Tests (2-3 hours)

- [ ] Create `tests/test_health.py` for `GET /health`
- [ ] Create `tests/test_doctors.py` for all doctor CRUD endpoints
- [ ] Create `tests/test_model.py` for model operations
- [ ] Run `pytest` suite; all tests must pass
- **Verification:** `pytest` returns zero failures

### Phase 1.7: Documentation and Handoff (1 hour)

- [ ] Update `.env.example` with new config keys (DATABASE_URL, etc.)
- [ ] Document the API contract in the spec
- [ ] Ensure no credentials are committed
- **Verification:** `.env.example` is consistent; `git status` shows no unexpected files

---

## Acceptance Criteria

- [ ] Backend starts successfully: `uvicorn app.main:app --reload` runs without errors
- [ ] Database tables are created through model metadata (SQLite `./app.db`)
- [ ] Doctor records can be created via POST `/doctors`
- [ ] Doctor records can be retrieved via GET `/doctors`
- [ ] Doctor records can be listed via GET `/doctors` (returns `[]` when empty)
- [ ] Doctor details can be viewed via GET `/doctors/{id}`
- [ ] Doctor details can be updated via PATCH `/doctors/{id}`
- [ ] Invalid input returns meaningful validation errors (422)
- [ ] Non-existent doctor returns 404
- [ ] Database operations persist after restarting the application
- [ ] Backend tests pass (all `pytest` tests in `tests/` pass)
- [ ] Seed script inserts synthetic doctors without duplicates on re-run
- [ ] UUID4 primary keys are used for doctor records
- [ ] Email uniqueness is enforced
- [ ] CORS configured for local frontend development
- [ ] No hardcoded API keys or credentials in the codebase
- [ ] `.env.example` contains all required configuration keys

---