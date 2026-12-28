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

The calling-agent flow is now deterministic and end to end. The frontend
starts calls, answers them, waits for a response, submits keypad input, and
shows the final outcome. The backend classifies valid keys, invalid keys, and
no-answer cases.

## Database Design

- **Supabase** stores customers, visits, technicians, waiting-list entries,
  call responses, and final schedule rows.
- **MongoDB Atlas** stores variable-length transcripts, extracted JSON, and
  decision logs.
- `call_events` stores every call step in Supabase.
- `callDocuments` stores the live transcript and event history in MongoDB Atlas.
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

Prompt 3 should add the detail agent, structured extraction, Hindi/English
free-text handling, and the follow-up conversation after confirm/reschedule.
