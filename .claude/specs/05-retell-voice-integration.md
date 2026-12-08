# 05 Retell AI Voice Integration

**Branch:** `feature/retell-voice-integration`

**Specification:** `specs/05-retell-voice-integration.md`

### Objective

Integrate Retell AI to conduct follow-up conversations with doctors who have not registered on the healthcare platform. This phase enables the system to automatically place phone calls to doctors and capture their responses, completing the onboarding workflow circle after email outreach and registration tracking.

### Features

#### 1. Retell Agent Setup

- Configure a Retell AI agent specifically for follow-up on platform registration invitations.
- Define the agent's purpose: courteously follow up after an invitation email has been sent, explain the registration process using approved information, and assess the doctor's interest.
- Provide the doctor's relevant context (name, specialty, reason for outreach) to the agent.
- Make it clear that the caller is an AI assistant — do not impersonate a human or claim to be a doctor.
- Support both real Retell API integration and a demo/simulation mode for development and testing.

#### 2. Conversation Behavior

The voice agent should follow this structured conversation flow:

- **Introduce itself** as an AI assistant calling about the healthcare platform invitation.
- **Confirm** it is speaking to the intended recipient (verify doctor identity if possible).
- **Explain** that an invitation email was sent to the doctor, inviting them to register on the platform.
- **Ask** whether the doctor has had an opportunity to review the invitation.
- **Answer basic questions** using only approved platform information (no invented features or medical claims).
- **Identify** whether the doctor is interested, not interested, wants a callback, or cannot be reached.
- **Record** a callback request when applicable, with preferred contact time.
- **Respect** a request not to be contacted again — update the doctor's opt-out status.
- **End** the conversation politely, thanking the doctor for their time.

#### 3. Call Initiation

- Create a Retell service adapter that wraps the Retell AI API.
- Trigger a call (or supported demo interaction) to the doctor's phone number.
- Pass the required doctor context: name, email, phone, and any relevant outreach ID.
- Store the Retell call ID in the workflow state and/or communication log.
- Update the outreach status to `call_in_progress` when a call is initiated.
- Handle provider failures and timeouts gracefully, falling back to demo mode.
- Support configurable call timing (do not call outside reasonable hours).

#### 4. Webhook Handling

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/webhooks/retell` | Receive call events and results from Retell |

The webhook should:

- Validate the webhook signature when supported by Retell's security model.
- Identify the related call using the provider reference (call ID).
- Handle repeated webhook events safely — check if the call outcome has already been processed.
- Extract the call status, transcript, and structured outcome when available.
- Update the communication log with the call result and summary.
- Update the outreach status to reflect the completed call outcome.
- Avoid processing the same final event more than once (idempotent processing).

#### 5. Outcome Processing

Map the conversation result to one of the supported outcomes:

- **Interested** — doctor wants to learn more or register
- **Callback requested** — doctor wants to be contacted at a later time
- **Not interested** — doctor declines further engagement
- **No answer** — doctor did not pick up
- **Wrong number** — the phone number is incorrect
- **Failed** — call could not be completed (timeout, technical issue)

A request to stop future contact should update the doctor's `opted_out` status to `True` and record this in the communication log.

### User Stories

**US-1: System initiates a voice call to a doctor who has not registered**

- As an automated workflow, I can trigger a voice call to a doctor who has not registered after email outreach.
- The system places a call using Retell AI with the doctor's context.
- The call outcome is recorded and the workflow progresses to completion.
- If real Retell calling is unavailable, the supported demo/simulation flow works without changing the rest of the application.

**US-2: Call outcome is processed and stored**

- As a system, I can receive the call outcome from Retell via webhook.
- The outcome is stored in the communication log and the outreach status is updated.
- The dashboard reflects the call result.

**US-3: Opt-out request is honored**

- As a doctor, if I request not to be contacted again during a call, the system updates my opt-out status.
- Future workflows for this doctor are stopped immediately.
- The opt-out is recorded in the database and visible via the API.

**US-4: Demo mode works for development**

- As a developer, I can test the voice integration flow without real Retell credentials.
- The demo mode simulates a call completion with a realistic outcome.
- The workflow processes the demo outcome identically to a real Retell call.

### Functional Requirements

| # | Requirement |
|---|-------------|
| FR-1 | **Retell agent configuration** The application must support configuring a Retell AI agent with agent ID, from number, and optional API key. |
| FR-2 | **Call initiation endpoint** A backend capability to initiate a call to a doctor via Retell AI, passing doctor context (name, phone, email). |
| FR-3 | **Call result processing** Process the outcome of a completed Retell call, mapping to one of the supported outcomes. |
| FR-4 | **Webhook endpoint** Receive and process Retell webhook events for call completion, status changes, and outcomes. |
| FR-5 | **Demo/simulation mode** When Retell credentials are not configured, the system must fall back to demo mode that simulates call completion with realistic outcomes. |
| FR-6 | **Opt-out handling** When a doctor requests not to be contacted again, the system must update the doctor's `opted_out` field to `True` and stop future workflows. |
| FR-7 | **Call context passing** The Retell call must pass relevant doctor context (name, specialty, outreach reason) as variables to the AI agent. |

### Non-Functional Requirements

| Category | Requirement |
|----------|-------------|
| **Performance** | Call initiation under 2 seconds when Retell credentials are configured; demo mode under 500ms. |
| **Reliability** | Demo mode must produce consistent outcomes for testing. Webhook processing must be idempotent — repeated events for the same call must not create duplicate records. |
| **Maintainability** | Retell integration code must follow existing project conventions (from earlier phases). All secrets from environment variables only; no hardcoded credentials. Clear separation between real API and demo modes. |
| **Security** | Never expose Retell API keys in frontend code or logs. Webhook signature validation prevents spoofed events. Outbound calls only initiated through the controlled backend API. |
| **Accessibility** | N/A (voice integration is backend-mediated). The AI agent's spoken responses should use inclusive, professional language. |

### User Flow

```text
Doctor does not register after email invitation →
Workflow reaches "initiate_call" stage →
  Retell service initiates call to doctor's phone number →
  Doctor answers and converses with AI agent →
  Call outcome is determined (interested / not_interested / no_answer / wrong_number / callback_requested / completed / failed) →
  Retell webhook sends call result to backend →
  Backend processes call outcome →
    If interested: Provide registration information, offer callback →
    If not_interested: End conversation, no further action →
    If callback_requested: Record callback request, schedule follow-up →
    If opted_out: Update doctor's opted_out status, stop future communication →
  Workflow updates outreach status to completed/failed →
  Dashboard reflects the call outcome
```

### UI/UX Requirements

N/A for this phase (backend-only feature). The Retell integration is orchestrated from the backend; the frontend dashboard will display call outcomes and status but has no direct interaction with the Retell API.

Any API response formats should be consistent with what the frontend expects, but no frontend work is included in this phase. The voice call results will be surfaced through the existing outreach and activity APIs.

### Backend Requirements

#### Retell Service

The existing `RetellService` in `backend/app/services/retell_service.py` must be enhanced to:

- Support both real API mode (when `RETELL_API_KEY`, `RETELL_AGENT_ID`, and `RETELL_FROM_NUMBER` are configured) and demo/simulation mode.
- `initiate_call(doctor_name, doctor_phone, doctor_email)` — start a call or return demo success.
- `process_call_result(call_id)` — retrieve call outcome, transcript, and summary from Retell (or return demo outcome).
- Pass doctor context variables to the Retell agent (name, email, specialty, outreach reason).

#### Webhook Endpoint

| Method | Endpoint | Auth | Request payload | Response |
|--------|----------|------|-----------------|----------|
| POST | `/webhooks/retell` | None (webhook) | `{ call_id: string, status: string, outcome: string (optional), transcript: string (optional), summary: string (optional) }` | `200: { success: boolean }` <br> `400: { error: string }` |

Business logic:

- Validate that `call_id` corresponds to an active workflow call.
- If the outcome has already been processed for this `call_id`, return 200 without creating duplicate records.
- Map the Retell outcome to the supported outcomes: `interested`, `not_interested`, `callback_requested`, `no_answer`, `wrong_number`, `completed`, `failed`.
- Update the communication log with the call result, summary, and outcome.
- Update the outreach status to reflect the completed call.
- Return 200 on successful processing.

#### Error Handling

- 400: Invalid webhook payload or unknown `call_id`.
- 404: Call not found or not associated with an active workflow.
- 500: Internal errors should return generic messages; real details captured in logs.

### Database Requirements

No new tables are required for Phase 5. The following existing tables are affected:

#### Doctors Table

- No column changes needed. The existing `opted_out` boolean field will be updated when a doctor requests not to be contacted again during a call.
- When `opted_out = True`, future outreach workflows for this doctor should be stopped immediately.

#### Communication Logs Table (Phase 2)

The existing communication logs table (from Phase 2) will store call-related entries:

- New `channel` value: `voice` (in addition to `email`)
- New `outcome` field: stores the call outcome (`interested`, `not_interested`, `no_answer`, `wrong_number`, `callback_requested`, `completed`, `failed`)
- The `provider_reference` field will store the Retell `call_id`
- The `content_or_summary` field will store the call transcript or summary

No migration is needed if the communication logs table already exists from Phase 2. If needed, a minor migration adds the `channel` and `outcome` columns.

#### Workflow/Outreach Table (Phase 4)

The existing outreach table may be updated to track call state:

- `call_status`: `pending`, `in_progress`, `completed`, `failed`
- `call_outcome`: the final call outcome
- `call_started_at`: timestamp when the call was initiated
- `call_completed_at`: timestamp when the call ended

### API Contract

#### POST `/webhooks/retell`

| Field | Description |
|-------|-------------|
| **HTTP method** | POST |
| **Endpoint** | `/webhooks/retell` |
| **Authentication** | None (public webhook endpoint from Retell) |
| **Request payload** | ```json { "call_id": "string", "status": "string", "outcome": "string (optional)", "transcript": "string (optional)", "summary": "string (optional)" }``` |
| **Response** | `200: { success: boolean }` — outcome processed successfully<br>`400: { error: string }` — invalid payload or unknown call_id<br>`404: { error: string }` — call not found or not associated with active workflow |
| **Error responses** | 400: `{"error": "Invalid webhook payload"}` or `{"error": "Unknown call_id"}`<br>404: `{"error": "Call not found"}` or `{"error": "No active workflow for this call"}` |

#### Response Schema (Success)

```json
{
  "success": true
}
```

### Edge Cases

| Scenario | Expected Behavior |
|----------|-------------------|
| Initiate call without Retell credentials | Return demo mode success; workflow proceeds as if call was initiated |
| Doctor says "not interested" during call | Record outcome as `not_interested`; update outreach status; no further calls to this doctor |
| Doctor requests to not be contacted again | Update doctor's `opted_out = True`; record outcome as `opted_out`; stop all future workflows for this doctor |
| Webhook received for a call that already has a processed outcome | Check `call_id`; if already processed, return 200 immediately without creating duplicate records |
| Webhook received for a call not associated with any active workflow | Return 404; the call may have been from a previous session or a different system |
| Network timeout during call initiation | Fall back to demo mode; record the timeout in errors; workflow proceeds to process_result with demo outcome |
| Call outcome is "callback_requested" | Record the callback request with preferred time; update outreach status to `callback_pending`; do not mark as completed yet |
| Multiple webhooks for the same call (idempotency issue) | Check if outcome already recorded for this `call_id`; if so, skip duplicate processing and return 200 |

### Security Considerations

| Risk | Mitigation |
|------|------------|
| **Webhook spoofing** | Validate Retell webhook signatures when supported. Even without signature validation, idempotency checks (by `call_id`) prevent duplicate processing. |
| **Call outcome exposure** | Call outcomes are stored in the communication log and outreach state, which are backend-protected. Do not expose raw transcripts or PII in API responses without redaction. |
| **Unauthorized call initiation** | Call initiation is only through the backend API, not directly triggerable by frontend users. Input validation on doctor_id and phone number. |
| **No authentication on webhook** | Retell webhooks are typically unauthenticated (Retell IP-based allowlisting). Idempotency by `call_id` is the primary defense against replay attacks. Consider adding a shared secret header in production. |
| **PII in call context** | Doctor name and phone number are passed to Retell as call context. These are already in the database and part of the public API. No additional exposure risk. |
| **Callback request privacy** | Callback times and requests are stored in the workflow state. Accessible only through authenticated API endpoints. |

### Testing Requirements

#### Unit Tests

- Test `RetellService.initiate_call()` in demo mode (no credentials) returns success with call_id.
- Test `RetellService.initiate_call()` with credentials configured attempts real API (mocked).
- Test `RetellService.process_call_result()` returns demo outcome (outcome, transcript, summary).
- Test webhook endpoint processes valid call result and returns success.
- Test webhook endpoint handles idempotent re-processing (same call_id twice).
- Test webhook endpoint returns 404 for unknown call_id.
- Test opt-out handling: webhook with outcome that triggers opted_out status update.

#### Integration Tests

- Test full workflow: email sent → registration checked → call initiated → outcome processed → outreach completed.
- Test full workflow with demo mode (no Retell credentials) — all stages complete successfully.
- Test that opted-out doctors are excluded from call initiation.
- Test that registered doctors skip the call stage entirely (verified in Phase 3 integration).

#### API Tests

- `POST /webhooks/retell` with valid payload returns 200 and processes outcome.
- `POST /webhooks/retell` with invalid payload returns 400.
- `POST /webhooks/retell` with unknown call_id returns 404.
- `POST /webhooks/retell` with duplicate call_id returns 200 (idempotent, no duplicate records).

#### Edge Case Tests

- Doctor interested in platform after call → registration information provided, workflow completes.
- Doctor not interested → workflow ends, no further action.
- Callback requested → callback scheduled, workflow not yet completed.
- Wrong number → outcome recorded, doctor marked as needing phone number update.
- No answer → outcome recorded, workflow may retry or mark as failed.
- Failed call (technical issue) → outcome recorded, workflow marks as failed.

### Implementation Plan

#### Phase 5.1: Retell Service Enhancement (2-3 hours)

- [ ] Enhance `backend/app/services/retell_service.py` with `initiate_call()` and `process_call_result()` methods.
- [ ] Add demo/simulation mode fallback when Retell credentials are not configured.
- [ ] Add doctor context variables (name, email, specialty) to call initiation.
- [ ] Verify existing service methods work correctly (they already exist but may need updates).
- **Verification:** `RetellService.initiate_call()` works in demo mode; `process_call_result()` returns expected outcome.

#### Phase 5.2: Webhook Endpoint (2-3 hours)

- [ ] Create `backend/app/api/routes/webhooks.py` with route for `POST /webhooks/retell`.
- [ ] Implement webhook payload validation and `call_id` lookup.
- [ ] Implement outcome processing: map Retell outcomes, update communication log, update outreach status.
- [ ] Implement idempotency check: prevent duplicate processing for same `call_id`.
- [ ] Implement opt-out handling when doctor requests not to be contacted.
- **Verification:** `POST /webhooks/retell` processes valid outcome; returns 200; re-processing same call_id is idempotent.

#### Phase 5.3: Documentation and Handoff (1 hour)

- [ ] Update the spec with the webhook API contract and Retell service details.
- [ ] Ensure no credentials are committed.
- [ ] Verify existing Retell service code is compatible.
- **Verification:** Spec is consistent; `git status` shows no unexpected files.

#### Phase 5.4: Testing (2-3 hours)

- [ ] Create `tests/test_retell.py` for Retell service unit tests.
- [ ] Create `tests/test_retell_webhook.py` for webhook endpoint tests.
- [ ] Run `pytest` suite; all tests must pass.
- **Verification:** `pytest` returns zero failures.

#### Phase 5.5: Acceptance Criteria Verification (1 hour)

- [ ] `POST /webhooks/retell` with valid payload returns 200 and processes outcome.
- [ ] `POST /webhooks/retell` with duplicate call_id returns 200 (idempotent).
- [ ] `POST /webhooks/retell` with unknown call_id returns 404.
- [ ] Retell service initiates call in demo mode when no credentials configured.
- [ ] Doctor opt-out is updated when requested during call flow.
- [ ] All new tests pass (`pytest` returns zero failures).
- [ ] No hardcoded API keys or credentials in the codebase.

### Acceptance Criteria

- [ ] Retell AI agent can be triggered through the backend to initiate a call.
- [ ] Call outcome is processed and stored in the communication log.
- [ ] Opt-out request during call updates doctor's `opted_out` status to `True`.
- [ ] Webhook processing is idempotent — repeated events for the same call do not create duplicate records.
- [ ] Demo mode works without Retell credentials for development and testing.
- [ ] All new tests pass (`pytest` returns zero failures).
- [ ] No hardcoded API keys or credentials in the codebase.
- [ ] `.env.example` is consistent with new requirements (adds `RETELL_API_KEY`, `RETELL_AGENT_ID`, `RETELL_FROM_NUMBER`).

### Dependencies

Phase 1 — Backend Foundation (doctors table, models, APIs already implemented)

Phase 2 — Email Outreach (communication logs table and email service; provides the logging infrastructure for call outcomes)

Phase 3 — Registration Tracking (registration_status field; workflow already checks this to decide whether to call)

Phase 4 — LangGraph Workflow Orchestration (workflow nodes and graph already include `initiate_call` and `process_result` nodes; this phase adds the Retell integration and webhook handling)

### Security Considerations (Summary)

- All Retell credentials (`RETELL_API_KEY`, `RETELL_AGENT_ID`, `RETELL_FROM_NUMBER`) from environment variables only; never hardcoded.
- Webhook idempotency by `call_id` prevents replay attacks and duplicate processing.
- Call outcomes and summaries are stored in the communication log, which is backend-protected.
- Doctor `opted_out` status is updated only through the controlled backend flow; no direct frontend manipulation.
- Outbound calls only initiated through the backend API, not triggerable by unauthenticated frontend users.
- No authentication required on the webhook for local development; signature validation can be added before production deployment.