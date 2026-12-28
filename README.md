# Voice AI Agent — Repair Visit Confirmation

Starter repository for the Shramii AI/ML Intern Assignment. It contains a
Next.js JavaScript call simulator and a FastAPI calling-agent service.

## Structure

```text
frontend/       Next.js JavaScript UI
backend/        FastAPI service, agent hooks, database adapters, mock data,
                prompts, schemas, and model definitions
demo-assets/    Demo script and final media
docs/           LangSmith and integration-design notes
render.yaml     FastAPI deployment configuration
```

## Planned Flow

```text
Call response -> Calling agent -> Detail agent -> Decision agent
                                  |                 |
                                  |                 +-> Human handoff
                                  +-> RAG answer
```

The calling-agent flow is deterministic and end to end. Confirm and
reschedule outcomes trigger the detail agent, which collects a free-text or
speech-like reply and extracts structured details. The RAG layer answers only
from the FAQ and price list and escalates unknown questions.

The decision agent builds tomorrow's deterministic technician schedule,
fills exact freed slots from the waiting list, and routes unclear, urgent,
unknown-pricing, and opt-out cases through explicit rules.

## Database Design

- **Supabase** stores customers, visits, technicians, waiting-list entries,
  call responses, and final schedule rows.
- **MongoDB Atlas** stores variable-length transcripts, extracted JSON, and
  decision logs.
- `call_events` stores every call step in Supabase.
- `callDocuments` stores the live transcript and event history in MongoDB Atlas.
- `extracted_details` stores the structured detail-agent result in Supabase.
- `final_schedule` stores the technician allocation and conflict-safe status.
- `decision_logs` stores one-line reasons and human-handoff flags.
- `opt_outs` records respected "do not call" requests.
- `backend/database/supabase/schema.sql` defines the relational tables.
- The unique `(technician_id, slot_start)` constraint prevents double booking.
- `backend/database/supabase/queries/tomorrow_schedule.sql` lists tomorrow's
  schedule by technician.
- `backend/database/mongodb-atlas/queries/find-human-handoff.js` finds cases
  sent to a human.

## Setup

Requirements: Node.js 20.9+, npm, and Python 3.12.

```powershell
Copy-Item .env.example .env
npm install --prefix frontend
py -3.12 -m venv backend/.venv
backend\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
```

Start the apps in separate terminals:

```powershell
npm run dev:frontend
npm run dev:backend
```

- Frontend: `http://localhost:3000`
- Backend health: `http://localhost:3001/api/health`
- The frontend uses `http://127.0.0.1:3001` by default to avoid localhost
  IPv4/IPv6 resolution failures. Set `NEXT_PUBLIC_API_URL` for a deployed
  backend.

## Validation

```powershell
npm run check
```

## Calling-Agent Flow

The frontend includes scripted demo buttons for:

- Confirm (`1`)
- Cancel (`2`)
- Reschedule (`3`)
- Wrong key (`7`)
- No answer

The backend persists `call_started`, `call_answered`, `response_received`,
and `call_ended` events in Supabase and MongoDB Atlas. Every response is
saved, including invalid input and no-answer outcomes.

LangSmith traces the calling-agent start, answer, and response runs. Each
run carries `case:<number>` and `outcome:<outcome>` tags.

The detail-agent extraction and RAG answer runs are also traced. RAG success
and miss outcomes receive separate outcome tags.

Decision traces use:

- `decision-agent-build` for a completed schedule
- `decision-agent-handoff` for urgent, unclear, or RAG-miss handoffs

The trace tags include `case:<number>`, `agent:decision`, and
`outcome:<outcome>`.

## Assignment Coverage

The foundation includes:

- Ringing, connected, waiting, outcome, and ended UI states
- Answer, hang up, retry, keypad, quick action, and submit controls
- Transcript and customer timeline surfaces
- 10 visits, 3 technicians, 4 waiting-list customers, FAQ entries, and prices
- Call response, extracted details, decision/handoff, and schedule schemas
- LangSmith tracing hooks
- Supabase and MongoDB Atlas call persistence
- Prompt and RAG outlines
- Detail-agent extraction with missing/uncertain fields
- FAQ and price-list RAG with explicit human fallback
- 10 Hindi/English extraction examples
- Deterministic decision agent and conflict-safe schedule
- Waiting-list filling for exact freed slots
- Human handoff for unclear, urgent, and unknown-pricing cases
- Opt-out logging and no-further-call handling
- Frontend decision summary and final technician allocation

Prompt 5 should add the integration design, flow diagram, and submission
demo assets.
