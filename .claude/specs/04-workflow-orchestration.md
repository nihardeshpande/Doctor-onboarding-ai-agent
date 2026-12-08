## Phase 4 — LangGraph Workflow Orchestration

**Branch:** `feature/workflow-orchestration`

**Specification:** `specs/04-workflow-orchestration.md`

### Objective

Connect the existing services into one coordinated onboarding workflow using LangGraph.

This is the central orchestration layer of the application, wiring together the email service, registration tracking, and (optionally) the Retell voice integration into a single coordinated graph.

### Features

#### 1. Workflow state

Create a typed state containing:

| Field               | Type                   | Description                      |
| ------------------- | ---------------------- | -------------------------------- |
| `doctor_id`         | Integer / UUID         | Related doctor                   |
| `outreach_id`       | Integer / UUID         | Related outreach record           |
| `doctor_details`    | Object                 | Cached doctor name, email, phone |
| `registration_status` | String                | `registered` / `not_registered`  |
| `email_status`      | String                 | `pending` / `sent` / `failed`    |
| `call_status`       | String                 | `pending` / `in_progress` / `completed` |
| `call_outcome`      | String, nullable       | `interested` / `not_interested` / `no_answer` / `wrong_number` / `callback_requested` / `completed` / `failed` |
| `current_stage`     | String                 | Current workflow stage            |
| `errors`            | Array of objects       | Recorded errors with timestamps  |

Keep the state limited to information required by the workflow.

#### 2. Workflow nodes

Implement the following LangGraph nodes:

| Node               | Responsibility                            |
| ------------------ | ----------------------------------------- |
| Load Doctor        | Retrieve doctor details from database      |
| Check Eligibility  | Check opt-out status and workflow eligibility |
| Send Email         | Invoke the email service                  |
| Check Registration | Retrieve registration status             |
| Prepare Call       | Recheck registration and call eligibility |
| Initiate Call      | Invoke the voice service (Retell)         |
| Process Result     | Process the call outcome                  |
| Update Status      | Persist the final workflow state          |

Each node should be a standalone, testable function that operates on the workflow state.

#### 3. Conditional routing

The graph should route based on state transitions:

- If `registration_status` is `registered`, mark the outreach completed (no call needed).
- If `registration_status` is `not_registered` and doctor has not opted out, continue toward voice follow-up.
- If the doctor has opted out, stop the workflow immediately.
- If email delivery fails, record the failure and do not pretend the invitation was sent.
- If call initiation fails, record the error without losing the previous workflow history.

#### 4. Workflow persistence

- Persist the workflow's progress in the `outreach` table.
- Make it possible to inspect the current stage at any point.
- Avoid repeating completed actions after an error (use explicit state flags).
- Use LangGraph's checkpointing or a durable execution approach appropriate for the chosen configuration.

#### 5. Outreach API

| Method | Endpoint                      | Purpose                   |
| ------ | ----------------------------- | ------------------------- |
| POST   | `/outreach/{doctor_id}/start` | Start onboarding          |
| GET    | `/outreach/{id}`              | Retrieve workflow details |

#### 6. Duplicate prevention

- Prevent multiple active workflows for the same doctor where they would conflict.
- Prevent duplicate email sends and voice calls.
- Use explicit workflow states and provider references to track completed actions.

### User Stories

**US-1: Operator starts outreach for a doctor**

- As an operator, I can select a doctor and start an onboarding workflow.
- The system creates a workflow record, sends an invitation email, and checks registration status.
- If the doctor is registered, the workflow completes without a call.
- If the doctor is not registered, the workflow proceeds to a voice follow-up.

**US-2: System handles registered doctors correctly**

- As an operator, when a doctor is already registered, the workflow should not send an email or initiate a call.
- The system should mark the outreach as completed and record the registration status.

**US-3: System respects opt-out status**

- As an operator, if a doctor has opted out, the system should refuse to initiate any communication.
- The workflow should terminate immediately and record the opt-out status.

**US-4: Errors are visible and recoverable**

- As an operator, if email delivery or call initiation fails, I can see the error details.
- The workflow should record the error and allow retry without repeating already-completed actions.

### Functional Requirements

| # | Requirement |
| - | ------------ |
| FR-1 | The workflow state must be typed and contain all fields needed by every node in the graph. |
| FR-2 | The LangGraph must have exactly seven nodes: Load Doctor, Check Eligibility, Send Email, Check Registration, Prepare Call, Initiate Call, Process Result, Update Status. |
| FR-3 | The graph must route correctly: registered → completed, not_registered → call flow, opted_out → stopped. |
| FR-4 | The `/outreach/{doctor_id}/start` endpoint must create a workflow record, invoke the email service, and start the graph. |
| FR-5 | The `/outreach/{id}` endpoint must return the current workflow state, current stage, and any errors. |
| FR-6 | Duplicate email sends and voice calls must be prevented using explicit state checks. |
| FR-7 | If a node fails, the error must be recorded in the `errors` field and the graph must advance to the next appropriate stage rather than repeating the failed action. |

### Non-Functional Requirements

| Concern | Requirement |
| -------- | ------------ |
| Performance | The workflow should complete the email-and-registration-check sequence in under 10 seconds under normal conditions. |
| Reliability | Workflow state must persist across application restarts. LangGraph checkpoints should survive process exits. |
| Maintainability | Each node must be a standalone function; no node should contain logic that belongs in another node. |
| Testability | Every node must have corresponding unit tests that can run without external services (use mocked providers). |

### User Flow

```text
Operator selects a doctor → 
Start Outreach → 
  Load Doctor node retrieves doctor details → 
  Check Eligibility node checks opt-out status → 
    If opted out: Stop workflow, record opt-out → 
    If eligible: 
      Send Email node invokes email service → 
      Check Registration node retrieves registration status → 
        If registered: Mark Completed node → END → 
        If not registered: 
          Prepare Call node rechecks eligibility → 
            Initiate Call node invokes Retell AI → 
            Process Result node processes call outcome → 
            Update Status node persists state → END
```

### UI/UX Requirements

- The dashboard outreach page should display the current workflow stage as a progress indicator.
- Clear status labels should show: `pending`, `email_sent`, `waiting_for_registration`, `call_in_progress`, `completed`.
- If the workflow is stopped (opt-out or error), a clear message should explain why.
- The operator should be able to restart the workflow from any stage if needed.
- Loading states should be shown when the graph is executing.

### Backend Requirements

| Requirement | Detail |
| ----------- | -------- |
| Routes | `POST /outreach/{doctor_id}/start`, `GET /outreach/{id}` |
| Business logic | LangGraph orchestrates the workflow nodes; each node calls a defined service (email, registration, Retell). |
| Validation | Input validation on the start endpoint (doctor must exist, not already in an active workflow). |
| Authorization | Only authenticated operators can start workflows; dashboard actions require valid session. |
| Error handling | Each node must handle its own errors and report them through the workflow state; the graph must not crash on individual node failure. |

### Database Requirements

| Requirement | Detail |
| ----------- | -------- |
| Affected tables | The existing `outreach` table (created in Phase 1) and `doctors` table. |
| New columns | The `outreach` table may need `current_stage`, `status`, `email_status`, `call_status`, `call_outcome`, `errors` (JSON/text), and `completed_at` if not already present. |
| Relationships | `outdoctors.doctor_id` → `doctors.id`. |
| Constraints | A doctor should not have more than one active (non-completed) outreach record at a time. |
| Indexes | Index on `outreach.current_stage` and `outreach.status` for workflow queries. |
| Migration requirements | Create or update the outreach migration to add workflow state columns. Do not break existing doctor data. |

### API Contract

| Method | Endpoint | Auth | Request payload | Response structure | Error responses |
| ------ | -------- | ---- | --------------- | ------------- | ------------- |
| POST | `/outreach/{doctor_id}/start` | Required | `{ doctor_id: integer }` | `200: { id, doctor_id, current_stage, status, email_status, call_status, call_outcome, errors[], created_at }` <br> `400: { error }` <br> `404: { error }` <br> `409: { error }` (duplicate active workflow) | |
| GET | `/outreach/{id}` | Required | None | `200: { id, doctor_id, current_stage, status, email_status, call_status, call_outcome, errors[], doctor_details, created_at, completed_at }` <br> `404: { error }` | |

### Edge Cases

| Scenario | Expected behavior |
| -------- | ----------------- |
| Doctor already registered when outreach starts | Skip email, mark outreach completed immediately. |
| Doctor opts out during workflow | Stop workflow, update doctor's opt-out status, do not send email or call. |
| Email delivery fails | Record error in `errors`, set `email_status` to `failed`, do not proceed to registration check as if email was sent. |
| Call initiation fails | Record error in `errors`, set `call_status` to `failed`, proceed to Update Status with failure noted. |
| Duplicate `start` request for same doctor while workflow is active | Return 409 Conflict, do not create second workflow or repeat external actions. |
| Webhook receives same event twice | Check provider_reference; if already processed, skip duplicate processing. |
| Network timeout during call | Record timeout in `errors`, set `call_status` to `failed`, allow retry from current stage. |
| LangGraph checkpoint loss | System should be able to reconstruct state from database; workflow should resume from last completed stage. |

### Security Considerations

| Risk | Mitigation |
| ---- | ------------ |
| Unauthorized workflow start | Require authentication/authorization on `/outreach/{doctor_id}/start`. Validate that the operator has permission to act on the given doctor. |
| Data exposure in workflow state | Do not store raw credentials or full conversation transcripts in the `errors` field or any persistent state. Summarize or redact sensitive information. |
| Duplicate external actions | Use explicit state tracking (`email_sent`, `call_initiated`) and provider references to ensure each action is only triggered once. |
| Injection through doctor_id | Validate `doctor_id` exists in the database and belongs to the authorized operator's scope. |
| LangGraph state tampering | Validate workflow state on each node transition; do not trust client-modified state. |

### Testing Requirements

| Test type | Description |
| --------- | ------------ |
| Unit tests | Each LangGraph node tested in isolation with mocked dependencies. |
| Integration tests | Full workflow execution from `start` endpoint with mocked email and Retell services. |
| API tests | `POST /outreach/{doctor_id}/start` and `GET /outreach/{id}` with various scenarios (registered doctor, opted-out doctor, duplicate request). |
| Edge case tests | Duplicate start, webhook replay, email failure, call timeout, opt-out during workflow. |
| Duplicate execution tests | Verify that starting an active workflow returns 409 and no external actions are repeated. |
| Mock providers | Use mocked email service and Retell demo mode in all automated tests. |

### Implementation Plan

| Phase | Tasks |
| ------ | ------- |
| **Phase 4A: State and graph structure** | - Define the typed workflow state class.<br>- Create the LangGraph with all seven nodes.<br>- Implement conditional routing logic.<br>- Add basic persistence (save state to database after each node). |
| **Phase 4B: API endpoints** | - Add `POST /outreach/{doctor_id}/start` endpoint.<br>- Add `GET /outreach/{id}` endpoint.<br>- Implement duplicate workflow prevention.<br>- Add input validation and error responses. |
| **Phase 4C: Database migration** | - Update outreach table migration to add `current_stage`, `status`, `email_status`, `call_status`, `call_outcome`, `errors` (JSON), `completed_at` columns.<br>- Add indexes on `current_stage` and `status`.<br>- Ensure backward compatibility with existing data. |
| **Phase 4D: Node implementations** | - Implement Load Doctor node (query database).<br>- Implement Check Eligibility node (check opt-out and active workflows).<br>- Implement Send Email node (call email service).<br>- Implement Check Registration node (read registration_status).<br>- Implement Prepare Call node (re-check eligibility).<br>- Implement Initiate Call node (call Retell service or demo mode).<br>- Implement Process Result node (extract outcome from call result).<br>- Implement Update Status node (persist final state). |
| **Phase 4E: Testing** | - Write unit tests for each node.<br>- Write integration tests for full workflow.<br>- Write API tests for both endpoints.<br>- Test edge cases (duplicate, opt-out, failure). |
| **Phase 4F: Review and merge** | - Review all changes against acceptance criteria.<br>- Run full test suite.<br>- Merge to `main` and delete feature branch. |

### Acceptance Criteria

- [x] Starting outreach creates a persistent workflow record in the database.
- [x] The email stage invokes the email service (or mock).
- [x] Registered doctors reach a completed state without a call being initiated.
- [x] Unregistered doctors proceed to the call stage (Retell or demo).
- [x] Opted-out doctors are excluded and the workflow stops immediately.
- [x] Errors are stored and visible in the workflow state and via the API.
- [x] Retrying a failed workflow does not repeat already completed external actions (idempotent).
- [x] Duplicate start requests for the same doctor while a workflow is active return 409 Conflict.
- [x] The `/outreach/{id}` endpoint returns the current stage, status, and any errors.
- [x] All nodes are unit-tested with mocked dependencies.
- [x] The full workflow integration test passes end-to-end with mocked services.

### Dependencies

Phases 1, 2, and 3.

### Specification Quality

- **Based on actual codebase:** Yes — reuses existing doctor model, email service, registration service, and outreach table from earlier phases.
- **Avoids unnecessary complexity:** State is limited to what the workflow needs; no overengineering.
- **Reuses existing architecture:** Nodes call explicitly defined services; graph uses patterns from existing code.
- **Specific enough for implementation:** Every requirement is numbered, routed, or explicitly defined.
- **Avoids vague requirements:** Routing logic, API contracts, and edge cases are all explicitly specified.
- **Avoids overengineering:** Seven nodes, minimal state, no unnecessary abstractions.
- **Considers backward compatibility:** Migration adds columns; existing doctor data is not broken.
- **Clearly distinguishes requirements from suggestions:** Acceptance criteria are measurable; non-functional concerns are noted but not over-specified.