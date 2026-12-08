# 02 Email Outreach

**Branch:** `feature/email-outreach`

**Phase:** 2 — Email Outreach

---
## Feature Overview

- **Feature number:** 02
- **Feature name:** Email Outreach
- **Purpose:** Implement real email delivery to invite doctors to register on the healthcare platform, with templated invitations, provider adapters, and communication logging.
- **Problem statement:** The backend foundation (Phase 1) stores doctor records and provides CRUD APIs, but there is no way to actually contact doctors. Without email outreach, the workflow cannot invite doctors to register, and subsequent phases (registration tracking, voice follow-ups) have no starting point. Email delivery must work reliably in both local development and deployed environments.
- **Expected outcome:** A reusable email service that can send invitation emails to doctors through Gmail SMTP (local) or an HTTPS email API (deployment), with templated content, provider error handling, and status logging in the database. The `POST /doctors/{id}/send-email` endpoint is functional and records delivery outcomes.

---
## Scope

### Included functionality

- Email service with provider adapter pattern (Gmail SMTP for local, HTTPS API for deployment)
- Invitation email template with doctor's name, platform purpose, registration link, and opt-out mechanism
- All credentials read from environment variables (never hardcoded)
- `POST /doctors/{id}/send-email` endpoint that triggers email delivery and logs the result
- Communication log entries storing provider reference, delivery status, timestamps, and errors
- Idempotency: repeated sends to the same doctor do not create duplicate invitations
- Fallback to standard template when OpenRouter LLM personalization is unavailable or fails

### Excluded functionality

- Real email delivery to external inboxes (use test accounts or mock provider in development)
- OpenRouter AI personalization as a hard requirement — it is optional with fallback
- Voice call integration (Phase 5)
- Registration status tracking (Phase 3)
- Dashboard display (Phase 6)
- Provider API keys or real service credentials

### Constraints

- All secrets (API keys, passwords) from environment variables only
- SQLite for local development, PostgreSQL for deployment
- No hardcoded API keys or credentials anywhere in the codebase
- Email template must be plain-text + simple HTML, no external dependencies
- Idempotent sends: re-invoking `send-email` on an already-sent invitation should be safe
- CORS configured for local frontend development (`localhost:3000`)

---
## User Stories

| US-1 | As a developer, I want to send an invitation email to a doctor via the API so I can test the outreach workflow. |
|------|------------------------------------------------------------------------------------------------------------------|
| **Acceptance criteria** | `POST /doctors/{id}/send-email` returns 200 and a communication log entry. The email reaches a test inbox with the doctor's name and registration link. |

| US-2 | As a developer, I want the email template to include the doctor's name and a registration link so the invitation is personalized. |
|------|------------------------------------------------------------------------------------------------------------------|
| **Acceptance criteria** | Email body contains the doctor's name and a URL that points to the registration endpoint. |

| US-3 | As a developer, I want repeated sends to the same doctor to be idempotent so I don't accidentally send duplicate invitations. |
|------|------------------------------------------------------------------------------------------------------------------|
| **Acceptance criteria** | Re-invoking `POST /doctors/{id}/send-email` returns the original communication log entry without creating a new send. |

| US-4 | As a developer, I want email delivery failures to be recorded and visible so I can diagnose issues. |
|------|------------------------------------------------------------------------------------------------------------------|
| **Acceptance criteria** | Failed sends create a communication log entry with `status = "failed"` and a `last_error` description. |

---
## Functional Requirements

| FR-1 | **Email service provider adapter**<br>The application must support sending emails through a provider adapter that can switch between Gmail SMTP (local) and an HTTPS email API (deployment). |
|------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **Test** | `pytest test_email_service.py -v` passes; service can be instantiated with `EMAIL_PROVIDER=smtp` or `EMAIL_PROVIDER=api` from environment. |

| FR-2 | **Email template**<br>The invitation email must include the doctor's name, a personalized greeting, a registration link, and an opt-out mechanism. |
|------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **Test** | rendered template for a doctor named "Dr. Alice Smith" includes "Dr. Alice Smith" and a registration URL. |

| FR-3 | **POST /doctors/{id}/send-email endpoint**<br>The endpoint must accept a doctor ID, trigger email delivery, and return a communication log entry. |
|------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **Test** | Returns 200 with created communication log record; returns 404 when doctor_id does not exist. |

| FR-4 | **Communication logging**<br>Every email send attempt must create a communication log entry with status, provider reference, timestamp, and error information when applicable. |
|------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **Test** | Database has a new `communication_logs` table entry after `send-email`; fields include `status`, `provider_reference`, `sent_at`, `error_message`. |

| FR-5 | **Idempotent sends**<br>Re-invoking `send-email` for the same doctor and same workflow stage must not create duplicate communication log entries. |
|------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **Test** | Second call returns the original log entry; database row count does not increase. |

| FR-6 | **Environment-based configuration**<br>All email credentials (API keys, SMTP passwords, sender addresses) must be read from environment variables. |
|------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **Test** | `EMAIL_PROVIDER`, `EMAIL_FROM`, `EMAIL_API_KEY`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD` are all read from `.env` or OS environment. |

---
## Non-Functional Requirements

| Category | Requirement |
|----------|-------------|
| **Performance** | Email send initiation under 2 seconds; actual SMTP send time depends on provider. |
| **Security** | Never expose credentials in responses or logs. Email sender address from environment. No patient or doctor PII leaked in error messages. |
| **Reliability** | Failed sends must not crash the API; errors are caught and logged. Idempotency prevents duplicate sends on retry. |
| **Maintainability** | Follow existing project conventions (from main spec and 01-backend-foundation). Provider adapter pattern allows swapping email services without changing business logic. |
| **Accessibility** | N/A (email content should be screen-reader friendly: semantic HTML, alt text on any images, logical reading order). |

---
## User Flow

```text
1. Developer or workflow invokes POST /doctors/{id}/send-email
2. Backend looks up the doctor by ID; returns 404 if not found
3. Backend renders the invitation email template with the doctor's data
4. Email service sends the email through the configured provider (SMTP or API)
5. Provider returns a message ID (or error)
6. Backend creates a communication_log entry:
   - doctor_id: the doctor's UUID
   - status: "sent" or "failed"
   - provider_reference: message ID from provider (on success) or error description (on failure)
   - sent_at: timestamp of the send attempt
   - error_message: NULL on success, populated on failure
7. API returns the communication log entry to the caller
8. If status is "failed", the workflow can retry or proceed to next stage without a sent email
```

---
## UI/UX Requirements

N/A for this phase (backend API only). The email template itself should be:

- Plain-text compatible with most email clients
- Simple HTML with fallback (no complex CSS, media queries, or external resources)
- Doctor name inserted safely (Pydantic validation prevents injection)
- Registration link as a clearly marked button or text link
- Opt-out link that respects the doctor's communication preferences
- All text uses inclusive, professional language appropriate for medical professionals

Follow existing design conventions from the main spec — API responses use consistent JSON schemas; email content follows the same principles of clarity and simplicity.

---
## Backend Requirements

### Routes and Endpoints

| Method | Endpoint | Purpose | Auth |
|--------|----------|---------|------|
| POST | `/doctors/{id}/send-email` | Send invitation email to a doctor | None (public for local dev) |

### Business Logic

- Doctor lookup by UUID; return 404 if not found
- Render invitation email template with doctor's name, email, and a registration link (`${BACKEND_URL}/register?doctor_id={id}`)
- Opt-out mechanism: include a link or instruction that, when clicked, marks the doctor as opted out (sets `opted_out = True`)
- Use the configured email provider adapter (SMTPEmailService or ApiEmailService) based on `EMAIL_PROVIDER` env var
- On successful send: create communication log with `status = "sent"` and `provider_reference` = message ID
- On failed send: create communication log with `status = "failed"` and `provider_reference` = error description; do not raise 500 to the caller
- Idempotency check: if a communication log already exists for this doctor with `status = "sent"` and the same `current_stage` (e.g., "email_sent"), return the existing log without resending

### Validation

- `doctor_id`: must be a valid UUID and correspond to an existing doctor record
- No other request body parameters required (email template uses doctor data from the model)

### Error Handling

- 404: Doctor not found
- 500: Email provider failure (caught and logged; returned as 500 with generic message, but communication log records the real error)
- 422: Invalid `doctor_id` format (not a UUID)
- All error responses include a `detail` field with a human-readable message

### Error Responses

| Status | Response |
|--------|----------|
| 404 | `{"detail": "Doctor not found"}` |
| 422 | `{"detail": "Invalid doctor ID format"}`, or `{"detail": "Doctor not found"}` |
| 500 | `{"detail": "Internal server error"}` — but communication log has the real error details |

---
## Database Requirements

### Affected Tables

In addition to the existing `doctors` table (Phase 1), this phase adds a new table:

### Communication Logs Table

Stores every email send attempt and its outcome.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | UUID | Primary key, default `gen_random_uuid()` | Unique identifier for the communication log entry |
| `doctor_id` | UUID | Foreign key → `doctors.id` | The doctor this email was sent to |
| `status` | String | Not null | One of: `sent`, `failed` |
| `provider_reference` | String | Nullable | Message ID from email provider on success; error description on failure |
| `sent_at` | DateTime | Nullable | Timestamp when the send attempt occurred |
| `current_stage` | String | Not null, default `"email_sent"` | Current workflow stage; used for idempotency |
| `created_at` | DateTime | Not null, default `now()` | Creation timestamp |
| `updated_at` | DateTime | Not null, default `now()`, onupdate `now()` | Last update timestamp |

### Relationships

- `communication_logs.doctor_id` → `doctors.id` (foreign key, not nullable)
- When a doctor is deleted, communication logs may be cascade-deleted or preserved (decide based on data retention policy)

### Constraints and Indexes

- Index on `doctor_id` for fast lookup of all communications per doctor
- Index on `status` for filtering sent vs failed emails
- Index on `current_stage` for workflow queries
- No unique constraints (multiple sends to the same doctor are allowed, but idempotency prevents duplicates at the application level)

### Migration Requirements

- Create initial migration using Alembic that creates the `communication_logs` table
- Migration must be reversible (downgrade drops the `communication_logs` table)
- No data migration needed (fresh table)
- Migration script stored in `backend/migrations/versions/`
- Add `EMAIL_PROVIDER`, `EMAIL_FROM`, `EMAIL_API_KEY`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD` to `.env.example`

---
## API Contract

### POST `/doctors/{id}/send-email`

| Field | Description |
|-------|-------------|
| **HTTP method** | POST |
| **Endpoint** | `/doctors/{id}/send-email` |
| **Authentication** | None (public, for local development) |
| **Path parameters** | `id`: UUID string of the doctor |
| **Request payload** | `{}` (empty — doctor data comes from the URL path) |
| **Response** | Created communication log entry |
| **Status code** | 200 on success (even if send failed — log captures the result)<br>404 if doctor not found<br>422 if `id` is not a valid UUID |
| **Error responses** | 404: `{"detail": "Doctor not found"}`<br>422: `{"detail": "Invalid doctor ID format"}`<br>500: `{"detail": "Internal server error"}` — communication log still created with `status = "failed"` |

### Response Schema (CommunicationLog Object)

```json
{
  "id": "string (UUID)",
  "doctor_id": "string (UUID)",
  "status": "sent | failed",
  "provider_reference": "string (message ID or error description)",
  "sent_at": "ISO 8601 datetime string" (nullable),
  "current_stage": "string",
  "created_at": "ISO 8601 datetime string",
  "updated_at": "ISO 8601 datetime string"
}
```

---
## Edge Cases

| Scenario | Expected Behavior |
|----------|-------------------|
| Send email to non-existent doctor | 404 `{"detail": "Doctor not found"}` |
| Send email when doctor is opted out | Still create a communication log with `status = "failed"` and error `"Doctor has opted out of communication"`; do not send the email |
| Send email twice to same doctor (same stage) | Return the original communication log entry; do not create a new row (idempotency) |
| SMTP timeout or API failure | Create communication log with `status = "failed"` and `provider_reference` = error description; return 200 with the failed log entry |
| Invalid UUID format in `{id}` | 422 `{"detail": "Invalid doctor ID format"}` |
| Email provider not configured (no SMTP/ API keys) | 500 with generic error; communication log created with `status = "failed"` and `provider_reference` describing the misconfiguration |
| Registration link in email is clicked | No automatic state change unless the workflow explicitly processes it; may redirect to a registration page |
| Doctor responds to opt-out link | Sets `doctor.opted_out = True` and creates a communication log entry with `status = "opted_out"` |

---
## Security Considerations

| Risk | Mitigation |
|------|------------|
| **Input validation bypass** | Pydantic validates all inputs; `doctor_id` is validated as UUID before any database lookup. Never trust client input. |
| **Email exposure** | Doctor emails are stored in the database and used in email sends, but are part of the public API. No redaction needed for Phase 2; future phases may restrict email visibility. |
| **Duplicate sends** | Idempotency check at the application level: return existing communication log if one already exists for this doctor and stage. Database index on `(doctor_id, status, current_stage)` supports efficient lookup. |
| **Mass assignment** | No request body fields to map to model — the endpoint uses only the `id` path parameter. No risk of unintended field updates. |
| **Error detail leakage** | Avoid leaking SQL or internal details in error messages. Use generic user-facing messages in API responses; real details are captured in the communication log for developer debugging only. |
| **No authentication in Phase 2** | Authentication will be added in later phases (Phase 7 deployment). For now, the API is open for local development only. Consider adding rate limiting or API key validation before production deployment. |
| **Provider credential exposure** | All email credentials (SMTP passwords, API keys) are read from environment variables only. Never committed to version control. The `.env` file is listed in `.gitignore`. |
| **Email spam risk** | Idempotency prevents accidental duplicate sends. Opt-out mechanism respects doctor preferences. Only send invitations through the controlled API, not via automated scripts. |

---
## Testing Requirements

### Unit Tests

- Test email service provider adapter (SMTP and API modes) can send messages
- Test email template rendering with various doctor data
- Test communication log model create/read operations
- Test endpoint: `POST /doctors/{id}/send-email` valid input
- Test endpoint: `POST /doctors/{id}/send-email` invalid UUID
- Test endpoint: `POST /doctors/{id}/send-email` doctor not found
- Test idempotency: second send returns original log

### Integration Tests

- Test full startup sequence (FastAPI + SQLAlchemy + email service)
- Test database persistence of communication logs across app restarts
- Test seed script runs without duplicates (adapted for communication logs)
- Test email service with mocked provider (SMTP connection refused, API returns error)

### API Tests

- `POST /doctors/{id}/send-email` with valid doctor ID returns 200 and communication log
- `POST /doctors/{id}/send-email` with invalid UUID returns 422
- `POST /doctors/{id}/send-email` with non-existent doctor returns 404
- Re-invoking `send-email` returns the original log entry (idempotency)
- Communication log has all expected fields (`status`, `provider_reference`, `sent_at`, `current_stage`)

### Edge Case Tests

- Doctor is opted out → send fails with appropriate log entry
- SMTP connection fails → log captures the timeout/error
- API key missing → log captures misconfiguration error
- Register link clicked in email → no automatic state change (or documented behavior)
- Doctor clicks opt-out link → `opted_out` set to `True`

### Test Configuration

- Use SQLite `./app.db` for all tests (never PostgreSQL in test suite)
- Use `pytest` with `httpx.AsyncClient` or `TestClient` for API tests
- Mock email provider in tests (never send real email in CI)
- Use `factory_boy` or similar for test data generation
- No external provider integrations in automated tests — mock or skip

---
## Implementation Plan

### Phase 2.1: Communication Logs Model and Migration (2-3 hours)

- [ ] Create `backend/app/models/communication_log.py` with SQLAlchemy model
- [ ] Add `communication_logs` table migration (`upgrade()` creates table, `downgrade()` drops it)
- [ ] Add `EMAIL_PROVIDER`, `EMAIL_FROM`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD` to `.env.example`
- [ ] Add migration to `env.py` if needed for new table
- **Verification:** `alembic upgrade head` creates the `communication_logs` table; model can be imported

### Phase 2.2: Email Service Provider Adapter (3-4 hours)

- [ ] Create `backend/app/services/email_service.py` with an abstract base class
- [ ] Implement `SMTPEmailService` using `smtplib` with Gmail settings from env vars
- [ ] Implement `ApiEmailService` using an HTTPS email API (resend/ SendGrid template; use placeholder for now)
- [ ] Provider selection based on `EMAIL_PROVIDER` env var (`smtp` or `api`)
- [ ] Handle provider errors and timeouts gracefully
- **Verification:** Service can be instantiated and `send()` method works with mocked provider

### Phase 2.3: Communication Log Routes and Endpoint (3-4 hours)

- [ ] Create `backend/app/api/routes/communication_logs.py` with route for `send-email`
- [ ] Implement `POST /doctors/{id}/send-email` endpoint
- [ ] Doctor lookup, template rendering, provider send, communication log creation
- [ ] Idempotency check: query existing logs before creating new one
- **Verification:** `POST /doctors/{id}/send-email` returns 200 with communication log; re-invocation returns same log

### Phase 2.4: Tests (2-3 hours)

- [ ] Create `tests/test_email_service.py` for email service unit tests
- [ ] Create `tests/test_communication_logs.py` for communication log tests
- [ ] Create `tests/test_send_email.py` for the `send-email` endpoint
- [ ] Run `pytest` suite; all tests must pass
- **Verification:** `pytest` returns zero failures

### Phase 2.5: Documentation and Handoff (1 hour)

- [ ] Update `.env.example` with new email configuration keys
- [ ] Document the API contract in the spec
- [ ] Ensure no credentials are committed
- **Verification:** `.env.example` is consistent; `git status` shows no unexpected files

---
## Acceptance Criteria

- [ ] `POST /doctors/{id}/send-email` returns 200 with a communication log entry
- [ ] Communication log entry has `status`, `provider_reference`, `sent_at`, `current_stage` fields
- [ ] Email template includes doctor's name and registration link
- [ ] Re-invoking `send-email` for the same doctor and stage returns the original log (idempotency)
- [ ] Failed delivery is recorded as `status = "failed"` with error description in `provider_reference`
- [ ] Doctor opted out → send fails with log entry explaining the opt-out
- [ ] Email credentials are never exposed in API responses or test output
- [ ] `.env.example` contains all required email configuration keys
- [ ] All new tests pass (`pytest` returns zero failures)
- [ ] Communication logs are queryable by `doctor_id`, `status`, and `current_stage`
- [ ] Migration creates `communication_logs` table and is reversible
- [ ] CORS configured for local frontend development

---