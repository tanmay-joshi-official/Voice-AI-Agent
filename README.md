# Voice AI Agent — Repair Visit Confirmation

It simulates a repair-desk phone call, extracts customer details, answers from
a small knowledge base, and builds a deterministic tomorrow schedule.

## Submission Map

| Requirement | Location |
| --- | --- |
| Next.js JavaScript UI | `frontend/` |
| FastAPI backend | `backend/main.py` |
| Calling agent | `backend/services/calling_agent.py` |
| Detail agent | `backend/services/detail_agent.py` |
| LangGraph state graph | `backend/services/agent_graph.py` |
| LangChain prompts / structured output | `backend/services/langchain_prompts.py` |
| Optional LangChain model call | `backend/services/langchain_model.py` |
| RAG FAQ / price layer | `backend/services/rag.py` |
| Decision and schedule agent | `backend/services/decision_agent.py` |
| Supabase schema and schedule query | `backend/database/supabase/` |
| MongoDB Atlas document/query samples | `backend/database/mongodb-atlas/` |
| Eight test-case results | `test-results/eight-cases.json` |
| Integration design | `docs/integration-design.md` |
| Sample outputs | `demo-assets/sample-outputs.json` |
| 10 extraction examples | `backend/fine-tuning/detail-extraction.jsonl` |

## Architecture

```mermaid
flowchart LR
    UI[Next.js phone UI] --> API[FastAPI API]
    API --> CALL[Calling agent]
    CALL -->|confirm / reschedule| DETAIL[Detail agent]
    CALL -->|cancel / opt-out| DECIDE[Decision agent]
    DETAIL -->|known details| DECIDE
    DETAIL -->|unclear| HUMAN[Human handoff]
    API --> RAG[RAG FAQ / price layer]
    RAG -->|miss| HUMAN
    RAG -->|known answer| DECIDE
    DECIDE --> SUPA[Supabase]
    DECIDE --> MONGO[MongoDB Atlas]
    API --> TRACE[LangSmith]
```

The LangGraph graph is in `backend/services/agent_graph.py`. It maintains
state and conditionally routes calling outcomes to detail extraction, RAG,
decision scheduling, or human handoff.

LangChain provides:

- prompt templates for detail extraction and RAG grounding
- Pydantic structured output for extraction
- optional `ChatGoogleGenerativeAI` calls using Gemini's free tier when
  `GOOGLE_API_KEY` is configured
- deterministic fallback behavior when no model key is present

RAG uses only `backend/mock-data/faqs.json` and
`backend/mock-data/price-list.json`. Unknown answers are explicitly
declared unknown and routed to a human.

## Database Design

### Supabase / PostgreSQL

PostgreSQL is used for structured operational data that needs:

- foreign keys and relational joins
- transactions and status consistency
- one schedule row per technician slot
- SQL queries for tomorrow's schedule

The relational tables include customers, visits, technicians, waiting list,
call responses, call events, extracted details, final schedule, decision logs,
and opt-outs.

The unique `(technician_id, slot_start)` constraint on `final_schedule`
prevents double booking. The schedule agent also checks conflicts before
writing.

### MongoDB Atlas

MongoDB is used for variable-shaped, append-friendly agent documents:

- call transcripts and event history
- extracted JSON
- schedule-run snapshots
- decision logs and human-handoff flags

The MongoDB query in
`backend/database/mongodb-atlas/queries/find-human-handoff.js` finds cases
sent to a human.

## Setup

Requirements:

- Node.js 20.9+
- npm
- Python 3.12

```powershell
Copy-Item .env.example .env
npm install --prefix frontend
py -3.12 -m venv backend/.venv
backend\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
```

Fill `.env` with your Supabase, MongoDB Atlas, and LangSmith credentials.
`GOOGLE_API_KEY` is optional; the deterministic fallback remains available.
The default model is `gemini-3.5-flash-lite`, a Gemini free-tier model.

Start the apps in separate terminals:

```powershell
npm run dev:frontend
npm run dev:backend
```

- Frontend: `http://localhost:3000`
- Backend health: `http://localhost:3001/api/health`
- API docs: `http://localhost:3001/docs`

The frontend uses `http://127.0.0.1:3001` by default. Set
`NEXT_PUBLIC_API_URL` to a deployed FastAPI URL.

## Run the Simulation

1. Open `http://localhost:3000`.
2. Click **Answer call** or one of the scripted demo buttons.
3. Use the keypad or quick action for `1`, `2`, or `3`.
4. Confirm/reschedule calls automatically open the detail follow-up.
5. Enter text or speech-like text and click **Extract structured details**.
6. Ask a known FAQ/price question or a missing question.
7. Click **Build final schedule** to see the final technician allocation.

The UI shows:

- ringing, connected, waiting, outcome, and ended states
- call timer
- live transcript
- customer timeline
- structured extracted JSON
- RAG answer or human handoff
- confirmed/cancelled/rescheduled/human/opt-out counts
- final technician allocation

## Reproduce the Eight Test Cases

Run:

```powershell
backend\.venv\Scripts\python.exe backend/tests/run_eight_cases.py
```

The runner writes `test-results/eight-cases.json` and asserts all eight
required outcomes.

| Case | Expected result |
| --- | --- |
| 1. Wrong key | `invalid_input` is logged |
| 2. No answer | `no_answer` is stored |
| 3. Confirm then cancel | detail reply routes to `cancel` |
| 4. Vague reschedule | preferred time is uncertain and routed to human |
| 5. Already full slot | second conflicting reschedule routes to human |
| 6. Burning smell | urgent safety case routes to human |
| 7. Unknown repair cost | RAG miss says it is unknown and routes to human |
| 8. Do not call | opt-out is logged and respected |

## LangSmith Traces

Set `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT`, and
`LANGSMITH_TRACING=true` in `.env`.

The project is configured to use `voice-ai-agent` by default. The trace tags
include:

- `case:<number>`
- `agent:<calling|detail|rag|decision>`
- `outcome:<outcome>`

The demo should show:

- one successful `decision-agent-build` trace
- one `decision-agent-handoff` trace
- one RAG success trace
- one RAG miss trace

Public LangSmith traces:

- [LangSmith trace 1](https://smith.langchain.com/public/af98df61-43a3-4efb-9ee0-8036413dcaa1/r/01a2bd6d-02d3-7800-b521-e9d8829e5369?start_time=2026-12-28T16%3A12%3A47.699913Z)
- [LangSmith trace 2](https://smith.langchain.com/public/71cc5848-0993-4a18-b800-91b6fbbc3a5b/r/01a2bd6e-01d8-74ee-bb91-91cdb5d0a5fa?start_time=2026-12-28T16%3A13%3A52.984177Z)

See `docs/langsmith.md` for trace details.

## Validation

```powershell
npm run check
```

This runs all eight test cases and builds the Next.js frontend.

## Demo and Integration

- `demo-assets/sample-outputs.json` - clean sample outputs
- `docs/integration-design.md` - APIs, webhooks, database tables, and failure
  handling