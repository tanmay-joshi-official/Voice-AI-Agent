# Voice AI Agent — Repair Visit Confirmation

Starter repository for the Shramii AI/ML Intern Assignment. It contains a
Next.js JavaScript phone-call UI and a FastAPI backend scaffold.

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

The current frontend is a UI shell. The backend currently receives responses
and exposes a health endpoint; agent business logic remains for Prompt 2.

## Database Design

- **Supabase** stores customers, visits, technicians, waiting-list entries,
  call responses, and final schedule rows.
- **MongoDB Atlas** stores variable-length transcripts, extracted JSON, and
  decision logs.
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

## Validation

```powershell
npm run check
```

## Assignment Coverage

The foundation includes:

- Ringing, in-call, and call-ended UI states
- Answer, hang up, retry, keypad, quick action, and submit controls
- Transcript and customer timeline surfaces
- 10 visits, 3 technicians, 4 waiting-list customers, FAQ entries, and prices
- Call response, extracted details, decision/handoff, and schedule schemas
- LangSmith configuration hooks
- Supabase and MongoDB Atlas adapter placeholders
- Prompt and RAG outlines

Prompt 2 can connect the frontend response action to FastAPI and implement the
calling agent, including wrong-key and no-answer handling.
