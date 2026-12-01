# Doctor Outreach & Onboarding Agent

## Product Specification and SDD Implementation Plan

**Project type:** Personal project
**Development approach:** Specification-Driven Development (SDD)
**Target timeline:** 2 days for the initial MVP
**Primary goal:** Build an AI-powered agent that contacts doctors, invites them to join a healthcare platform, checks whether they register, and follows up through an AI voice agent when they do not.

---

# 1. Project Overview

## 1.1 Problem

Healthcare platforms need to onboard doctors before patients can use their services. Manually contacting doctors, sending invitations, tracking registrations, and following up with those who have not registered can be repetitive and time-consuming.

This project automates that process through an AI-powered outreach workflow.

## 1.2 Proposed Solution

Build a system that:

1. Stores doctor information in a database.
2. Sends doctors an email inviting them to register on a healthcare platform.
3. Checks whether each doctor has registered.
4. If a doctor has not registered, initiates a follow-up through an AI voice agent.
5. Understands the doctor's response and records the call outcome.
6. Tracks the entire onboarding process through a live dashboard.

The system should work as a coordinated workflow rather than a collection of independent scripts.

## 1.3 Main Workflow

```text
             Doctor Database
                    |
                    v
             Select Doctor
                    |
                    v
           Start Outreach Workflow
                    |
                    v
             Send Invitation Email
                    |
                    v
          Check Registration Status
                    |
             +------+------+
             |             |
          Registered    Not Registered
             |             |
             v             v
       Mark Completed   Trigger AI Voice
                           Agent
                             |
                             v
                      Doctor Responds
                             |
                             v
                    Process Call Outcome
                             |
                             v
                     Update Database
                             |
                             v
                     Update Dashboard
```

## 1.4 Project Goals

- Automate doctor outreach and follow-ups.
- Use an AI agent to manage the outreach workflow.
- Integrate real email delivery.
- Integrate Retell AI for voice interactions.
- Maintain a reliable record of every communication.
- Provide a dashboard to monitor and manage onboarding.
- Deploy the application so it can be accessed online.
- Keep the initial implementation within free-tier services wherever possible.

## 1.5 Out of Scope for the Initial Version

The following are intentionally excluded from the MVP:

- A complete patient-facing healthcare platform.
- Real hospital or clinic management.
- Production doctor identity verification.
- Payment processing.
- Complex CRM functionality.
- Multiple organizations and tenant management.
- Advanced analytics and reporting.
- Automated bulk campaigns without operator approval.

These can be considered separately after the initial system is working.

---

# 2. Technology Stack

| Layer               | Technology                                         | Responsibility                                             |
| ------------------- | -------------------------------------------------- | ---------------------------------------------------------- |
| Backend             | Python, FastAPI                                    | API and application logic                                  |
| Agent orchestration | LangGraph                                          | Multi-step outreach workflow                               |
| ORM                 | SQLAlchemy                                         | Database operations                                        |
| Database            | SQLite locally, PostgreSQL for deployment          | Persistent storage                                         |
| Frontend            | Next.js, TypeScript                                | Dashboard                                                  |
| Styling             | Tailwind CSS                                       | UI styling                                                 |
| LLM                 | OpenRouter                                         | Email personalization and response processing where needed |
| Email               | Gmail SMTP locally; HTTPS email API for deployment | Email delivery                                             |
| Voice               | Retell AI                                          | AI voice interactions                                      |
| Testing             | Pytest                                             | Backend and workflow tests                                 |
| Frontend hosting    | Vercel                                             | Dashboard deployment                                       |
| Backend hosting     | Render or another suitable free-tier host          | API deployment                                             |
| Version control     | Git and GitHub                                     | Branch-based development                                   |

### Important implementation constraints

- Do not hardcode API keys or credentials.
- Keep provider integrations behind service interfaces so providers can be replaced.
- Use SQLite for local development and PostgreSQL for deployment.
- Render free services may sleep when inactive.
- Render generally blocks outbound SMTP ports, so use an HTTPS email API for deployed email delivery.
- Free hosting and provider quotas can change. Verify current limits before deployment.
- Treat Retell's demo/simulation capability as the fallback if real telephony requires paid credits or additional setup.

---

# 3. Architecture

## 3.1 Backend

Responsible for:

- Doctor management.
- Outreach initiation.
- Registration tracking.
- Workflow execution.
- Communication history.
- Retell integration.
- Webhook handling.
- Dashboard data APIs.

## 3.2 Agent Layer

LangGraph coordinates the workflow.

The agent should not independently perform unrestricted actions. It should call explicitly defined application tools for sending emails, checking registration, and initiating calls.

Proposed graph:

```text
START
  |
  v
Load Doctor
  |
  v
Check Eligibility
  |
  v
Send Email
  |
  v
Check Registration
  |
  +---- Registered ----> Mark Completed ----> END
  |
  +---- Not Registered
             |
             v
      Check Eligibility Again
             |
             v
       Initiate Voice Call
             |
             v
      Process Call Result
             |
             v
       Update Outreach
             |
             v
            END
```

The workflow should persist its progress. If an execution fails, the system should be able to identify the last completed stage rather than blindly repeating every action.

## 3.3 Frontend

The dashboard communicates with the backend through REST APIs.

It should display actual database information and workflow states, not hardcoded sample metrics.

## 3.4 Suggested Repository Structure

```text
doctor-outreach-agent/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── routes/
│   │   │   │   ├── doctors.py
│   │   │   │   ├── outreach.py
│   │   │   │   ├── activity.py
│   │   │   │   └── webhooks.py
│   │   │   └── dependencies.py
│   │   │
│   │   ├── agents/
│   │   │   ├── outreach_graph.py
│   │   │   ├── state.py
│   │   │   └── nodes.py
│   │   │
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   │   ├── email_service.py
│   │   │   ├── registration_service.py
│   │   │   └── retell_service.py
│   │   │
│   │   ├── database/
│   │   ├── core/
│   │   └── main.py
│   │
│   ├── tests/
│   ├── requirements.txt
│   └── .env.example
│
├── frontend/
│   ├── app/
│   ├── components/
│   ├── lib/
│   ├── types/
│   └── package.json
│
├── specs/
│   ├── 01-backend-foundation.md
│   ├── 02-email-outreach.md
│   ├── 03-registration-tracking.md
│   ├── 04-workflow-orchestration.md
│   ├── 05-retell-voice-integration.md
│   ├── 06-dashboard.md
│   ├── 07-deployment.md
│   └── 08-integration-testing.md
│
├── SPEC.md
├── README.md
└── .gitignore
```

---

# 4. Database Design

The initial database should contain three primary tables.

## 4.1 Doctors

Stores doctor information.

| Field               | Type           | Description                      |
| ------------------- | -------------- | -------------------------------- |
| id                  | Integer / UUID | Primary key                      |
| name                | String         | Doctor's name                    |
| email               | String         | Email address                    |
| phone               | String         | Phone number                     |
| city                | String         | Doctor's city                    |
| specialization      | String         | Medical specialization           |
| registration_status | String         | registered / not_registered      |
| opted_out           | Boolean        | Whether the doctor has opted out |
| created_at          | DateTime       | Creation timestamp               |
| updated_at          | DateTime       | Last update                      |

## 4.2 Outreach

Stores the current onboarding workflow state.

| Field             | Type               | Description                       |
| ----------------- | ------------------ | --------------------------------- |
| id                | Integer / UUID     | Primary key                       |
| doctor_id         | Foreign key        | Related doctor                    |
| current_stage     | String             | Current workflow stage            |
| status            | String             | Current outreach status           |
| email_sent_at     | DateTime           | Email timestamp                   |
| call_started_at   | DateTime           | Call start timestamp              |
| call_completed_at | DateTime           | Call completion timestamp         |
| next_action_at    | DateTime, nullable | Scheduled follow-up if applicable |
| last_error        | Text, nullable     | Most recent failure               |
| created_at        | DateTime           | Creation timestamp                |
| updated_at        | DateTime           | Last update                       |

## 4.3 Communication Logs

Stores every email and voice interaction.

| Field              | Type             | Description                 |
| ------------------ | ---------------- | --------------------------- |
| id                 | Integer / UUID   | Primary key                 |
| doctor_id          | Foreign key      | Related doctor              |
| outreach_id        | Foreign key      | Related outreach            |
| channel            | String           | email / voice               |
| status             | String           | sent / failed / completed   |
| subject            | String, nullable | Email subject               |
| content_or_summary | Text             | Message or call summary     |
| outcome            | String, nullable | Interaction result          |
| provider_reference | String, nullable | Email or Retell provider ID |
| created_at         | DateTime         | Interaction timestamp       |

Use database migrations rather than manually modifying production database tables.

## 4.4 Status Definitions

Suggested outreach statuses:

- `pending`
- `email_sent`
- `waiting_for_registration`
- `registered`
- `call_pending`
- `call_in_progress`
- `interested`
- `callback_requested`
- `not_interested`
- `no_answer`
- `wrong_number`
- `opted_out`
- `failed`
- `completed`

Keep registration status separate from outreach status. A doctor may be registered even if an earlier outreach attempt failed.

Suggested call outcomes:

- `interested`
- `callback_requested`
- `not_interested`
- `no_answer`
- `wrong_number`
- `completed`
- `failed`

---

# 5. Development Phases

Each phase must have its own specification, Git branch, implementation, and tests.

Do not begin implementing a phase until its specification has been reviewed.

## Phase 1 — Backend Foundation

**Branch:** `feature/backend-foundation`

**Specification:** `specs/01-backend-foundation.md`

### Objective

Create the backend foundation, database connection, initial data models, and basic doctor management APIs.

### Features

**1. FastAPI setup**

- Create the FastAPI application.
- Configure application startup.
- Add a health-check endpoint.
- Configure environment variables.
- Configure CORS for local frontend development.
- Add consistent error handling.

**2. Database setup**

- Configure SQLAlchemy.
- Create a database connection/session manager.
- Configure SQLite for local development.
- Prepare database configuration for PostgreSQL.
- Add database migrations.

**3. Doctor model**

- Create the Doctors table.
- Define the required fields and constraints.
- Add appropriate indexes.
- Validate email and required fields.

**4. Doctor APIs**

| Method | Endpoint        | Purpose               |
| ------ | --------------- | --------------------- |
| GET    | `/health`       | Check backend health  |
| GET    | `/doctors`      | List doctors          |
| POST   | `/doctors`      | Create a doctor       |
| GET    | `/doctors/{id}` | Get doctor details    |
| PATCH  | `/doctors/{id}` | Update doctor details |

**5. Seed data**

- Add a script to insert synthetic doctor records.
- Avoid inserting duplicate records on repeated execution.
- Use clearly fictional records for development.

### Acceptance Criteria

- Backend starts successfully.
- Database tables are created through migrations.
- Doctor records can be created, retrieved, updated, and listed.
- Invalid input returns meaningful validation errors.
- Database operations persist after restarting the application.
- Backend tests pass.

### Dependencies

None.

---

## Phase 2 — Email Outreach

**Branch:** `feature/email-outreach`

**Specification:** `specs/02-email-outreach.md`

### Objective

Implement real email delivery to invite doctors to register on the platform.

### Features

**1. Email service**

- Create a reusable email service.
- Support sending emails through a provider adapter.
- Use Gmail SMTP for local testing if available.
- Use an HTTPS email API for deployment.
- Read all credentials from environment variables.
- Handle provider errors and timeouts.

**2. Email template**

- Create an invitation email template.
- Include the doctor's name.
- Explain the platform's purpose.
- Include a registration link.
- Include contact information or a reply option.
- Include an opt-out mechanism.

**3. Optional AI personalization**

- Use OpenRouter to personalize the email.
- Provide the LLM with approved doctor information and a fixed prompt.
- Do not let the model invent platform features, doctor details, or medical claims.
- If the LLM fails, fall back to the standard template.
- Keep the email usable without an LLM API key.

**4. Communication logging**

- Store the email status.
- Store the provider reference when available.
- Record the timestamp.
- Record delivery errors.
- Do not log secrets or sensitive credentials.

**5. Outreach API**

| Method | Endpoint                   | Purpose                  |
| ------ | -------------------------- | ------------------------ |
| POST   | `/doctors/{id}/send-email` | Send an invitation email |

This endpoint can be implemented as an internal service operation instead if the workflow phase is responsible for invoking it.

### Acceptance Criteria

- An email reaches a controlled test inbox.
- The email includes the correct doctor information.
- Failed delivery is recorded.
- Successful delivery is recorded.
- Repeated requests do not accidentally send duplicate invitations.
- Email credentials are never exposed to the frontend.

### Dependencies

Phase 1.

---

## Phase 3 — Registration Tracking

**Branch:** `feature/registration-tracking`

**Specification:** `specs/03-registration-tracking.md`

### Objective

Implement a mock registration system that allows the application to determine whether a doctor has registered.

This phase simulates the registration status of a doctor. It does not implement a complete registration platform.

### Features

**1. Registration status**

- Use the `registration_status` field in the Doctors table.
- Support `registered` and `not_registered`.
- Default newly created doctors to `not_registered`.

**2. Registration API**

| Method | Endpoint                     | Purpose                    |
| ------ | ---------------------------- | -------------------------- |
| PATCH  | `/doctors/{id}/registration` | Update registration status |

Example request:

```json
{
  "registration_status": "registered"
}
```

**3. Registration service**

- Create a service that checks a doctor's registration status.
- Return a consistent result to the workflow.
- Keep the service independent of the database implementation.

**4. Workflow safety**

- A registered doctor must not receive an unnecessary voice follow-up.
- Check registration again immediately before initiating a call.
- Support changing registration status during an active onboarding process.

### Acceptance Criteria

- Registration status can be updated.
- The status persists in the database.
- The registration service returns the correct status.
- Registered doctors are excluded from voice follow-ups.
- The workflow can use the registration service without directly accessing database internals.

### Dependencies

Phase 1.

---

## Phase 4 — LangGraph Workflow Orchestration

**Branch:** `feature/workflow-orchestration`

**Specification:** `specs/04-workflow-orchestration.md`

### Objective

Connect the existing services into one coordinated onboarding workflow using LangGraph.

This is the central orchestration layer of the application.

### Features

**1. Workflow state**

Create a typed state containing:

- `doctor_id`
- `outreach_id`
- `doctor_details`
- `registration_status`
- `email_status`
- `call_status`
- `call_outcome`
- `current_stage`
- `errors`

Keep the state limited to information required by the workflow.

**2. Workflow nodes**

Implement the following nodes:

| Node               | Responsibility                            |
| ------------------ | ----------------------------------------- |
| Load Doctor        | Retrieve doctor details                   |
| Check Eligibility  | Check opt-out and workflow eligibility    |
| Send Email         | Invoke the email service                  |
| Check Registration | Retrieve registration status              |
| Prepare Call       | Recheck registration and call eligibility |
| Initiate Call      | Invoke the voice service                  |
| Process Result     | Process the call outcome                  |
| Update Status      | Persist the final workflow state          |

**3. Conditional routing**

- If the doctor is registered, mark the outreach completed.
- If the doctor is not registered, continue toward voice follow-up.
- If the doctor has opted out, stop the workflow.
- If email delivery fails, record the failure and do not pretend the invitation was sent.
- If call initiation fails, record the error without losing the previous workflow history.

**4. Workflow persistence**

- Persist the workflow's progress in the database.
- Make it possible to inspect the current stage.
- Avoid repeating completed actions after an error.
- Use a durable execution approach appropriate for the chosen LangGraph configuration.

**5. Outreach API**

| Method | Endpoint                      | Purpose                   |
| ------ | ----------------------------- | ------------------------- |
| POST   | `/outreach/{doctor_id}/start` | Start onboarding          |
| GET    | `/outreach/{id}`              | Retrieve workflow details |

**6. Duplicate prevention**

- Prevent multiple active workflows for the same doctor where they would conflict.
- Prevent duplicate email sends and voice calls.
- Use explicit workflow states and provider references to track completed actions.

### Acceptance Criteria

- Starting outreach creates a persistent workflow record.
- The email stage invokes the email service.
- Registered doctors reach a completed state without a call.
- Unregistered doctors proceed to the call stage.
- Opted-out doctors are excluded.
- Errors are stored and visible.
- Retrying a failed workflow does not repeat already completed external actions.

### Dependencies

Phases 1, 2, and 3.

---

## Phase 5 — Retell AI Voice Integration

**Branch:** `feature/retell-voice-integration`

**Specification:** `specs/05-retell-voice-integration.md`

### Objective

Integrate Retell AI to conduct follow-up conversations with doctors who have not registered.

### Features

**1. Retell agent setup**

- Configure a Retell AI agent.
- Define its purpose as following up on a platform registration invitation.
- Provide the doctor's relevant context.
- Explain the registration process using approved information.
- Keep the conversation natural and concise.
- Make it clear that the caller is an AI assistant.
- Do not impersonate a human or claim to be a doctor.

**2. Conversation behaviour**

The voice agent should:

- Introduce itself.
- Confirm that it is speaking to the intended recipient.
- Explain that an invitation email was sent.
- Ask whether the doctor has had an opportunity to review it.
- Answer basic questions using approved platform information.
- Identify whether the doctor is interested.
- Record a callback request when applicable.
- Respect a request not to be contacted again.
- End the conversation politely.

**3. Call initiation**

- Create a Retell service adapter.
- Trigger a call or supported demo interaction.
- Pass the required doctor context.
- Store the Retell call ID.
- Update the outreach status to `call_in_progress` when appropriate.
- Handle provider failures and timeouts.

**4. Webhook handling**

| Method | Endpoint           | Purpose                         |
| ------ | ------------------ | ------------------------------- |
| POST   | `/webhooks/retell` | Receive call events and results |

The webhook should:

- Validate the webhook signature when supported.
- Identify the related call using the provider reference.
- Handle repeated webhook events safely.
- Extract the call status, transcript or summary, and structured outcome when available.
- Update the communication log.
- Update the outreach status.
- Avoid processing the same final event more than once.

**5. Outcome processing**

Map the conversation to one of the supported outcomes:

- Interested
- Callback requested
- Not interested
- No answer
- Wrong number
- Failed

A request to stop future contact should update the doctor's opt-out status.

### Acceptance Criteria

- The Retell agent can be triggered through the backend.
- A supported test interaction can be completed.
- The call ID is stored.
- The final call result is received and processed.
- The communication log contains the result and summary.
- The dashboard can retrieve the call outcome.
- Repeated webhooks do not create duplicate records.
- If real phone calling is unavailable, the supported Retell simulation/demo flow can be used without changing the rest of the application.

### Dependencies

Phases 1 and 4.

---

## Phase 6 — Dashboard

**Branch:** `feature/dashboard`

**Specification:** `specs/06-dashboard.md`

### Objective

Build a web dashboard to monitor doctors, outreach workflows, and communication activity.

### Features

**1. Dashboard overview**

Display:

- Total doctors.
- Registered doctors.
- Doctors awaiting registration.
- Emails successfully sent.
- Calls completed.
- Active outreach workflows.
- Recent activity.

All metrics must come from backend APIs.

**2. Doctors page**

Display a table containing:

- Doctor name.
- Email.
- Phone.
- City.
- Specialization.
- Registration status.
- Outreach status.

Additional functionality:

- Search by name or email.
- Filter by city.
- Filter by specialization.
- Filter by registration status.
- Open doctor details.
- Add a synthetic doctor record.

**3. Doctor details**

Display:

- Doctor information.
- Registration status.
- Current onboarding status.
- Communication history.
- Email details.
- Call summary and outcome.
- Relevant timestamps.

**4. Outreach page**

Allow the operator to:

- Select a doctor.
- Start an onboarding workflow.
- View the current workflow stage.
- View email delivery status.
- View registration status.
- View call status and outcome.

Show clear feedback when an action succeeds or fails.

**5. Activity page**

Display a chronological list of communication events:

- Email sent.
- Email failed.
- Registration status changed.
- Voice call initiated.
- Voice call completed.
- Call outcome recorded.
- Doctor opted out.

Include timestamps and useful error information.

**6. Frontend integration**

- Use a shared API client.
- Define TypeScript types for backend responses.
- Handle loading, empty, and error states.
- Refresh workflow details after relevant actions.
- Do not expose provider credentials in frontend code.

**7. UI requirements**

- Clean, professional interface.
- Responsive layout.
- Clear status indicators.
- Consistent navigation.
- Useful empty states.
- No hardcoded dashboard statistics.

### Acceptance Criteria

- Dashboard loads real data from the backend.
- Doctor records can be listed and searched.
- A doctor can be added.
- An outreach workflow can be started.
- Workflow progress and communication history are visible.
- Registration and call outcomes are reflected in the UI.
- Loading and error states are handled.

### Dependencies

Phases 1 through 5.

---

## Phase 7 — Deployment

**Branch:** `feature/deployment`

**Specification:** `specs/07-deployment.md`

### Objective

Deploy the frontend, backend, and database so the application can be accessed online.

### Features

**1. Database**

- Set up a hosted PostgreSQL database.
- Configure the backend database URL.
- Run migrations against the hosted database.
- Verify that data persists.

**2. Backend deployment**

- Configure the production start command.
- Set environment variables through the hosting provider.
- Configure frontend CORS origins.
- Configure webhook URLs.
- Verify API availability.
- Ensure write and outreach endpoints are not publicly unrestricted.

**3. Frontend deployment**

- Deploy the Next.js application to Vercel.
- Configure the production backend URL.
- Verify API communication.
- Check production build errors.
- Verify responsive behaviour.

**4. Provider configuration**

- Configure the production email provider.
- Configure Retell credentials and webhook URL.
- Configure OpenRouter credentials if AI personalization is enabled.
- Keep all secrets on the backend.

**5. Production safeguards**

- Do not expose API keys.
- Add basic access control for dashboard write and outreach actions.
- Validate incoming requests.
- Protect webhook endpoints.
- Avoid logging private credentials or unnecessary personal information.

### Acceptance Criteria

- The frontend is publicly accessible.
- The backend is accessible from the frontend.
- The hosted database is connected.
- Doctor and outreach records persist.
- Email provider configuration works.
- Retell webhook configuration works.
- Secrets are not present in frontend bundles or public source files.

### Dependencies

Phases 1 through 6.

---

## Phase 8 — Integration Testing and Finalization

**Branch:** `feature/integration-testing`

**Specification:** `specs/08-integration-testing.md`

### Objective

Verify that the entire system works from doctor creation to the final outreach outcome.

### Test Scenarios

**Scenario 1: Doctor registers**

1. Create a doctor.
2. Start outreach.
3. Verify that an invitation email is sent.
4. Change the mock registration status to `registered`.
5. Verify that the workflow stops without initiating a call.
6. Verify the final status on the dashboard.

Expected result: The doctor is marked as registered and the outreach is completed.

**Scenario 2: Doctor does not register**

1. Create a doctor.
2. Keep registration status as `not_registered`.
3. Start outreach.
4. Verify that an invitation email is sent.
5. Verify that the workflow proceeds to voice follow-up.
6. Complete a Retell test interaction.
7. Verify that the call outcome is stored.
8. Verify that the dashboard displays the outcome.

Expected result: The doctor has a recorded voice follow-up outcome.

**Scenario 3: Doctor opts out**

1. Create a doctor.
2. Mark the doctor as opted out.
3. Attempt to start outreach.

Expected result: The system refuses to initiate communication.

**Scenario 4: Email failure**

1. Simulate an email provider failure.
2. Start outreach.
3. Verify that the error is recorded.
4. Verify that the system does not mark the email as successfully sent.

Expected result: The workflow reports the failure without creating false success records.

**Scenario 5: Duplicate execution**

1. Start an outreach workflow.
2. Attempt to start another workflow for the same doctor while the first is active.
3. Verify that duplicate external actions are prevented.

Expected result: No duplicate email or call is triggered.

**Scenario 6: Duplicate webhook**

1. Send the same Retell completion event more than once.
2. Verify that the communication history is not duplicated.
3. Verify that the final outreach status remains consistent.

Expected result: Webhook processing is idempotent.

### Final Acceptance Criteria

- All critical workflow scenarios pass.
- Backend tests pass.
- Frontend build succeeds.
- No credentials are committed.
- Dashboard data is persistent.
- The README contains setup and deployment instructions.
- The complete application can be demonstrated using the deployed frontend.

### Dependencies

All previous phases.

---

# 6. API Summary

The following is the initial API surface. Individual phase specifications may refine request and response schemas.

| Method | Endpoint                      | Description              |
| ------ | ----------------------------- | ------------------------ |
| GET    | `/health`                     | Backend health           |
| GET    | `/doctors`                    | List doctors             |
| POST   | `/doctors`                    | Create doctor            |
| GET    | `/doctors/{id}`               | Doctor details           |
| PATCH  | `/doctors/{id}`               | Update doctor            |
| PATCH  | `/doctors/{id}/registration`  | Update mock registration |
| POST   | `/doctors/{id}/opt-out`       | Opt out of communication |
| POST   | `/outreach/{doctor_id}/start` | Start outreach           |
| GET    | `/outreach/{id}`              | Outreach details         |
| GET    | `/activity`                   | Communication activity   |
| POST   | `/webhooks/retell`            | Retell events            |

Use consistent response schemas, HTTP status codes, input validation, and error responses.

---

# 7. SDD and Git Workflow

Each phase must follow the same development process.

## 7.1 Development Cycle

```text
Create Feature Branch
        |
        v
Write Feature Specification
        |
        v
Review Specification
        |
        v
Implement Small Tasks
        |
        v
Run Tests
        |
        v
Review Changes
        |
        v
Meet Acceptance Criteria?
        |
     +--+--+
     |     |
    No    Yes
     |     |
     v     v
   Fix   Merge to Main
     |     |
     +-----+
```

## 7.2 Branch Naming

| Phase                  | Branch                             |
| ---------------------- | ---------------------------------- |
| Backend foundation     | `feature/backend-foundation`       |
| Email outreach         | `feature/email-outreach`           |
| Registration tracking  | `feature/registration-tracking`    |
| Workflow orchestration | `feature/workflow-orchestration`   |
| Retell integration     | `feature/retell-voice-integration` |
| Dashboard              | `feature/dashboard`                |
| Deployment             | `feature/deployment`               |
| Integration testing    | `feature/integration-testing`      |

## 7.3 Rules for Every Phase

1. Start from the latest `main`.
2. Create the phase-specific branch.
3. Read the main project specification.
4. Read the phase-specific specification.
5. Implement only the features described in that phase.
6. Break implementation into small tasks.
7. Test each task before moving to the next.
8. Review the complete changes.
9. Confirm that all acceptance criteria pass.
10. Merge into `main`.
11. Start the next phase from the updated `main`.

Do not combine unrelated phases into one branch.

Do not implement future features unless they are necessary for the current phase.

---

# 8. Environment Configuration

Create a `.env.example` file containing the required configuration keys.

Example:

```env
APP_ENV=development
DATABASE_URL=sqlite:///./app.db

OPENROUTER_API_KEY=

EMAIL_PROVIDER=
EMAIL_FROM=
EMAIL_API_KEY=

SMTP_HOST=
SMTP_PORT=
SMTP_USERNAME=
SMTP_PASSWORD=

RETELL_API_KEY=
RETELL_AGENT_ID=
RETELL_FROM_NUMBER=

FRONTEND_URL=http://localhost:3000
BACKEND_URL=http://localhost:8000
```

Use the appropriate environment-specific database and provider settings.

Never commit the real `.env` file.

---

# 9. Testing Strategy

Testing should happen throughout development rather than only at the end.

## Backend

- Model tests.
- API tests.
- Database tests.
- Email service tests.
- Registration service tests.
- LangGraph routing tests.
- Retell webhook tests.
- Duplicate execution tests.

## Frontend

- API integration.
- Loading and error states.
- Doctor list and search.
- Outreach initiation.
- Status display.
- Activity history.

## Integration

- Registered doctor flow.
- Unregistered doctor flow.
- Opt-out flow.
- Provider failure flow.
- Duplicate workflow prevention.
- Duplicate webhook handling.

Use mocked providers in automated tests. Real email delivery and real voice interactions should be limited to controlled test accounts and explicitly initiated tests.

---

# 10. Definition of Done

The initial project is complete when:

- A doctor can be added to the database.
- An invitation email can be sent.
- Email communication is logged.
- Registration status can be checked and updated.
- Registered doctors do not receive unnecessary follow-up calls.
- Unregistered doctors can proceed to the Retell voice interaction.
- Call outcomes are stored.
- The LangGraph workflow coordinates the process.
- The dashboard displays current database and workflow information.
- The application is deployed and accessible online.
- Critical automated tests pass.
- The project README explains setup, configuration, and usage.

---

# 11. Final Project Principle

Build this as a reliable workflow-driven application, not simply an AI chatbot connected to email and phone APIs.

The database should be the source of truth. LangGraph should coordinate the workflow. Provider services should handle external communication. The dashboard should expose the actual state of the system.

Every phase should leave the project in a working state before the next phase begins.

**The priority is a complete, reliable MVP first. Additional capabilities should be designed as separate specifications after this version is finished.**
