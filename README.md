# Doctor Outreach & Onboarding Agent

**Ward List** is an AI-assisted workflow that invites doctors to join a healthcare platform, checks whether they register, and follows up with an AI voice call when they do not.

It is built as a **reliable, observable workflow** rather than a chatbot: every step is coordinated by LangGraph, every email and call is logged, and the database is the source of truth for each doctor's onboarding state.

---

## The problem it solves

Onboarding doctors is repetitive manual work:

- Someone has to find the doctor's contact details.
- Someone has to send an invitation and remember who was contacted.
- Someone has to check whether the doctor registered.
- Someone has to call the ones who did not, and write down what happened.

Ward List automates that loop and gives an operator a live dashboard showing exactly where every doctor stands.

---

## How it works — the 60-second version

1. An operator adds a doctor (name, email, phone, city, specialization) or seeds a test list.
2. The operator starts onboarding for that doctor.
3. The workflow checks two things first: **has the doctor opted out?** and **are they already registered?**
4. If neither applies, it sends an invitation email and records the delivery result.
5. It checks registration again.
6. If the doctor still has not registered, Retell AI places a follow-up phone call.
7. When the call ends, Retell posts the result to a webhook. The outcome, summary, and transcript are stored.
8. The dashboard and activity feed show every step, including errors and the final outcome.

**The manager takeaway:** the system does the repetitive outreach, never contacts a doctor who opted out, never calls a doctor who already registered, and leaves an audit trail for every action.

---

## Agent flow diagram

GitHub renders Mermaid diagrams automatically.

```mermaid
flowchart TD
    S(["Operator starts onboarding"]) --> L["Load doctor record"]
    L --> O{"Opted out?"}
    O -- Yes --> STOPPED["Stop<br/>status: stopped — no contact"]
    O -- No --> R1{"Already registered?"}
    R1 -- Yes --> COMPLETED["Complete<br/>status: completed — no contact"]
    R1 -- No --> E["Send invitation email"]
    E --> EO{"Delivered?"}
    EO -- No --> FAILED["Fail<br/>status: failed — error recorded, no call"]
    EO -- Yes --> R2{"Registered now?"}
    R2 -- Yes --> COMPLETED
    R2 -- Not yet --> P["Prepare call<br/>recheck opt-out, registration, email"]
    P --> C["Place AI voice call<br/>via Retell"]
    C --> CO{"Call placed?"}
    CO -- No --> FAILED
    CO -- Yes --> W["Call in progress"]
    W --> SAVE["Persist the outreach record<br/>email, call status, errors"]
    W -.->|"Retell webhook (later)"| OUT["Record final outcome<br/>summary and transcript"]
    OUT --> U["Update doctor, outreach,<br/>and communication log"]
    STOPPED --> SAVE
    COMPLETED --> SAVE
    FAILED --> SAVE
```

**Same flow as plain text** (for slides or chat):

```text
Start
 └─ Load doctor record
     ├─ Opted out? ────────────── yes ──> Stop (no email, no call)
     └─ Already registered? ───── yes ──> Complete (no email, no call)
          └─ Send invitation email
               ├─ Not delivered? ───────> Fail (record error, no call)
               └─ Check registration
                    ├─ Registered? ─────> Complete
                    └─ Not registered ──> Prepare call
                                             └─ Place AI voice call
                                                  ├─ Failed? ──> Fail (record error)
                                                  └─ In progress ──> Save run
                                                        └─ Retell webhook ──> Record outcome ──> Update dashboard
```

On the main (unregistered) path, the workflow's node sequence is:

```text
load_doctor → check_eligibility → send_email → check_registration
            → prepare_call → initiate_call → process_result → update_status
```

Every terminal path — completed, failed, or stopped — funnels into `update_status`, so an outreach record is always persisted.

---

## System architecture

```mermaid
flowchart LR
    UI["Ward List dashboard<br/>Next.js"] -->|"same-origin /api/*"| PROXY["Next.js server route<br/>attaches API key"]
    PROXY -->|"REST"| API["FastAPI backend<br/>+ LangGraph workflow"]
    API --> DB[("SQLite locally<br/>PostgreSQL in production")]
    API -->|"invitation email"| MAIL["Email provider<br/>SMTP or Resend API"]
    API -->|"place call"| VOICE["Retell AI<br/>voice agent"]
    VOICE -.->|"POST /webhooks/retell"| API
```

- The browser never talks to the backend directly. It calls `/api/*` on the Next.js server, which forwards the request and attaches the server-side API key.
- The backend owns all provider credentials. Nothing sensitive is shipped to the browser.
- Retell delivers call results to a dedicated webhook, which is routed straight to the backend.
- Local development uses SQLite; production uses PostgreSQL.

### Call-result sequence

```mermaid
sequenceDiagram
    actor Op as Operator
    participant UI as Dashboard
    participant API as Backend
    participant WF as LangGraph
    participant Mail as Email provider
    participant Voice as Retell AI

    Op->>UI: Start onboarding
    UI->>API: POST /outreach/{doctor_id}/start
    API->>WF: Run workflow
    WF->>WF: Load doctor, check opt-out and registration
    opt Doctor opted out or already registered
        WF-->>API: Stop or complete (no contact)
    end
    WF->>Mail: Send invitation email
    Mail-->>WF: Delivery result
    WF->>WF: Re-check registration
    opt Still not registered
        WF->>Voice: Place follow-up call
        Voice-->>WF: Provider call ID
    end
    WF-->>API: Persist outreach state
    API-->>UI: Run status (polled until terminal)
    Note over Voice,API: The call is still in progress
    Voice->>API: Webhook with outcome, summary, transcript
    API->>API: Update log, outreach, and opt-out flag
    Op->>UI: Reopen the doctor or activity page
    UI->>API: GET /outreach/{id} or /activity
    API-->>UI: Final outcome
```

The call is asynchronous: the workflow run finishes after the call is placed. The real outcome arrives later through the webhook and is written to the communication log and outreach record.

---

## What the dashboard shows

| Page | Purpose |
| --- | --- |
| **Overview** (`/`) | Registration percentage, emails delivered, calls completed, active runs, and recent activity. All figures come from the database — nothing is hardcoded. |
| **Doctors** (`/doctors`) | Searchable, filterable roster. Add a doctor, see registration and opt-out status. |
| **Doctor detail** (`/doctors/[id]`) | Full record, communication history, registration toggle, send-invitation action, and start-onboarding action. |
| **Outreach** (`/outreach`) | Select a doctor, start a run, and watch the current stage update live. |
| **Activity** (`/activity`) | Chronological feed of every email, call, outcome, error, and opt-out event. |

---

## Workflow steps in detail

| Node | What it does | Failure behaviour |
| --- | --- | --- |
| `load_doctor` | Loads the doctor and stops immediately if they opted out. | Missing doctor → error. Opted out → stopped. |
| `check_eligibility` | Skips email and call for an already-registered doctor. | Missing doctor → error. |
| `send_email` | Sends the invitation through the configured email adapter. Reuses an existing sent log instead of resending. | Provider error → email marked failed, run fails, no call. |
| `check_registration` | Re-reads the doctor's registration status. | Missing doctor → error. |
| `prepare_call` | Rechecks registration, opt-out, and that the email was actually sent. | Registered → complete. Opted out → stopped. Email not sent → error. |
| `initiate_call` | Places the Retell call (or a demo call) and stores the provider call ID. | Provider error → call failed, error recorded. |
| `process_result` | Records the call stage; the final outcome is supplied by the webhook. | — |
| `update_status` | Persists status, email/call state, outcome, errors, and completion time. | Missing outreach → error. |

---

## Safety and reliability rules

- **Registered doctors are never contacted.** Eligibility is checked before the email and again before the call.
- **Opted-out doctors are stopped before any contact.** A `not_interested` or `opted_out` call outcome also sets the doctor's opt-out flag automatically.
- **No duplicate emails.** An existing successful email log is reused.
- **No duplicate calls for the same run.** A stored call reference is reused.
- **Duplicate starts are rejected.** A doctor with a non-terminal outreach gets HTTP `409` instead of a second run.
- **Webhooks are idempotent.** A call whose outcome is already stored returns `200` without creating duplicate records.
- **Failures are recorded, never disguised as success.** A failed email stops the call path; provider errors land in the outreach `errors` array.
- **Access control.** When `DASHBOARD_API_KEY` is set, every mutating endpoint requires a matching `X-API-Key`. The key is attached server-side by the dashboard proxy and never reaches the browser. The Retell webhook can require an `X-Retell-Secret`.
- **Demo mode.** With no email or Retell credentials, the app uses simulated providers so the entire flow can be demonstrated safely.

---

## Data model

| Table | Holds | Key fields |
| --- | --- | --- |
| `doctors` | The roster | `id`, `name`, `email`, `phone`, `city`, `specialization`, `registration_status`, `opted_out` |
| `outreach` | One onboarding run | `id`, `doctor_id`, `current_stage`, `status`, `email_status`, `call_status`, `call_outcome`, `registration_status`, `errors`, `completed_at` |
| `communication_logs` | Every email and call | `id`, `doctor_id`, `channel` (`email`/`voice`), `status`, `current_stage`, `provider_reference`, `outcome`, `content_or_summary`, `error_message` |

Registration status is kept separate from outreach status: a doctor can be registered even if an earlier outreach run failed.

### Status values

| Field | Values |
| --- | --- |
| Outreach `status` | `pending`, `completed`, `failed`, `stopped` |
| Email `email_status` | `pending`, `sent`, `failed` |
| Call `call_status` | `pending`, `in_progress`, `completed`, `failed` |
| `call_outcome` | `interested`, `callback_requested`, `not_interested`, `no_answer`, `wrong_number`, `completed`, `failed` (the webhook also accepts `opted_out`) |

---

## API reference

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Health check |
| `GET` | `/doctors` | List doctors; filter by `registration_status`, `opted_out`, `specialization` |
| `POST` | `/doctors` | Create a doctor \* |
| `GET` | `/doctors/{id}` | Doctor details |
| `PATCH` | `/doctors/{id}` | Update a doctor \* |
| `PATCH` | `/doctors/{id}/registration` | Update mock registration status \* |
| `POST` | `/doctors/{id}/send-email` | Send the invitation email \* |
| `POST` | `/outreach/{doctor_id}/start` | Run the onboarding workflow \* |
| `GET` | `/outreach/{id}` | Fetch one outreach run |
| `GET` | `/stats` | Dashboard aggregate counts |
| `GET` | `/activity` | Communication feed; optional `?doctor_id=` |
| `POST` | `/webhooks/retell` | Receive Retell call results † |

\* Requires `X-API-Key` when `DASHBOARD_API_KEY` is configured.
† Requires `X-Retell-Secret` when `RETELL_WEBHOOK_SECRET` is configured.

Interactive API docs are available at `/docs` while the backend is running.

---

## Tech stack

| Layer | Technology |
| --- | --- |
| Backend | Python 3.12, FastAPI, SQLAlchemy 2, Alembic |
| Agent orchestration | LangGraph (`StateGraph` with conditional routing) |
| Database | SQLite locally, PostgreSQL in production |
| Frontend | Next.js 16, React 19, TypeScript, Tailwind CSS 4 |
| Email | SMTP (Gmail) locally, Resend HTTPS API in deployment, demo adapter without credentials |
| Voice | Retell AI, with a demo mode when credentials are absent |
| Testing | Pytest (83 backend tests) |
| Deployment | Vercel Services — one project, two services (FastAPI + Next.js) |

---

## Repository layout

```text
backend/
  app/
    api/routes/       doctors, registration, email, outreach, webhooks, dashboard
    workflow/         LangGraph state, nodes, and graph builder
    services/         email adapters, email templates, Retell adapter
    models/           Doctor, Outreach, CommunicationLog
    schemas/          request/response validation
    core/             configuration and API-key guard
    database/         engine and session
    main.py           FastAPI application
  migrations/         Alembic migrations
  scripts/            synthetic doctor seed script
  tests/              backend test suite
  main.py             Vercel entrypoint
frontend/
  src/app/            Overview, Doctors, Doctor detail, Outreach, Activity
  src/app/api/        same-origin server proxy to the backend
  src/components/     shared UI
  src/lib/            typed API client and formatting helpers
vercel.json           two-service deployment configuration
.claude/specs/        product spec and phase specifications
```

---

## Run it locally

### Prerequisites

- Python 3.12+
- Node.js 20.9+ (22+ recommended) and npm

### Backend

```bash
cd backend
python -m venv .venv

# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt

# Windows
copy .env.example .env
# macOS / Linux
cp .env.example .env

alembic upgrade head
python scripts/seed_doctors.py
uvicorn app.main:app --reload --port 8000
```

The API is at `http://localhost:8000`, with docs at `http://localhost:8000/docs`.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

The dashboard is at `http://localhost:3000`.

### Demo walkthrough — no credentials needed

Leave the email and Retell values empty in `.env`. The app then uses simulated providers, so nothing is actually sent or called.

1. Start the backend and frontend.
2. Open **Doctors** and add a doctor with a phone number.
3. Open the doctor and press **Start onboarding**, or use the **Outreach** page.
4. Watch the stage progress: invitation → registration check → call → completed.
5. Open **Activity** to see the email and call entries.
6. Try again with the doctor marked **registered**: the run completes without sending an email or placing a call.

This is the safest way to demonstrate the flow to a manager or stakeholder.

---

## Configuration

All backend settings live in `backend/.env` (see `backend/.env.example`). The frontend needs at most a `.env.local` for deployment-specific values.

| Variable | Used by | Purpose |
| --- | --- | --- |
| `APP_ENV` | Backend | `development` or `production` |
| `DATABASE_URL` | Backend | SQLite locally, PostgreSQL in production; the psycopg driver is selected automatically |
| `FRONTEND_URL` | Backend | Allowed CORS origin |
| `BACKEND_URL` | Both | Link base for invitation emails; backend target for the frontend proxy (provided by the Vercel service binding in production) |
| `DASHBOARD_API_KEY` | Both | When set, mutating endpoints require `X-API-Key`; the frontend proxy sends it server-side |
| `EMAIL_PROVIDER` | Backend | `smtp` or `api` |
| `EMAIL_FROM` | Backend | Sender address |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD` | Backend | SMTP credentials |
| `EMAIL_API_KEY` | Backend | Resend API key for hosts that block SMTP |
| `RETELL_API_KEY`, `RETELL_AGENT_ID`, `RETELL_FROM_NUMBER` | Backend | Retell voice configuration |
| `RETELL_WEBHOOK_SECRET` | Backend | Optional shared secret for the Retell webhook |
| `NEXT_PUBLIC_API_URL` | Frontend | Optional API base; defaults to same-origin `/api` |

**Demo mode:** if the selected email provider has no credentials, or any Retell credential is missing, that channel falls back to a simulated adapter. The workflow still runs and logs normally.

---

## Testing

```bash
cd backend
pytest
```

The suite uses a fresh in-memory SQLite database per test and forces email/voice demo mode, so tests never contact real providers. Current result: **83 passed**. Frontend checks:

```bash
cd frontend
npm run lint
npm run build
```

---

## Deployment on Vercel

The repository is configured for **Vercel Services** in `vercel.json`:

- `backend` — the FastAPI app (`main:app`), reachable at `/api/*`.
- `frontend` — the Next.js dashboard, serving every other path.
- `/webhooks/*` is rewritten directly to the backend so Retell can reach it.

Deployment steps:

1. Import the repository into Vercel and deploy. The two services are declared in `vercel.json`.
2. Provision PostgreSQL (for example Neon through the Vercel Marketplace) and set `DATABASE_URL` on the backend service.
3. Run the migrations against the hosted database: `alembic upgrade head` with the production `DATABASE_URL`.
4. Set the backend environment variables: `DATABASE_URL`, `FRONTEND_URL` (your production URL), `BACKEND_URL`, `DASHBOARD_API_KEY`, and the email/Retell credentials.
5. Set `DASHBOARD_API_KEY` on the frontend service to the same value. It is read only in the server-side proxy, not shipped to browsers.
6. In Retell, set the webhook URL to `https://<your-domain>/webhooks/retell` and configure `RETELL_WEBHOOK_SECRET`.
7. Verify `GET /health`, then run the demo flow and confirm that records persist.

Secrets belong in the hosting provider's environment settings, never in the repository.

---

## Current limitations

- **Registration is simulated.** A doctor's registration status is a toggle in the dashboard; there is no real registration portal yet.
- **The run ends when the call is placed.** The final call outcome arrives asynchronously via webhook. Until it arrives, the stored outcome is a provisional `callback_requested`.
- **No global outreach-run list API.** The dashboard remembers the last run per doctor in the browser; the Activity page is the global history.
- **No automatic retry or resume.** Runs execute synchronously and the LangGraph checkpointer is in memory. The outreach row is the durable record, but a crashed run has to be restarted manually.
- **Single shared API key.** This is operator access control, not per-user accounts or audit-level identity.
- **Fixed email template.** The optional LLM email personalization from the original specification is not included.
- **Demo providers are the default without credentials.** A "sent" email or placed call in demo mode is simulated, not real.

These are deliberate scope choices for the MVP; each can be extended without changing the workflow's core shape.

---

## More context

- Full product specification and phase plan: [`.claude/specs/main-spec.md`](.claude/specs/main-spec.md)
- Phase specifications: [`.claude/specs/`](.claude/specs/)
- Development guidelines: [`AGENTS.md`](AGENTS.md)

The guiding principle: **the database is the source of truth, LangGraph coordinates the workflow, provider services handle external communication, and the dashboard exposes the actual state of the system.**
