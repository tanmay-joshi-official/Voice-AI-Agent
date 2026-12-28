# Booking Platform Integration Design

This page shows one integration path for an existing booking platform. The
Voice AI Agent remains a separate service and communicates through HTTP APIs,
webhooks, and two database systems.

```mermaid
flowchart LR
    B[Booking platform] -->|POST /api/calls/start| A[Voice AI Agent API]
    B -->|customer / visit webhook| A
    A -->|call response| C[Calling agent]
    C -->|confirm / reschedule| D[Detail agent]
    C -->|cancel / opt-out| E[Decision agent]
    D -->|structured details| F{RAG or human?}
    F -->|known FAQ / price| G[RAG answer]
    F -->|missing / unclear| H[Human handoff]
    G --> E
    D --> E
    E -->|final schedule| I[Supabase]
    E -->|decision log| J[MongoDB Atlas]
    A -->|webhook result| B
    I -->|schedule query| B
```

## APIs

| Endpoint | Purpose |
| --- | --- |
| `POST /api/calls/start` | Create a simulated call and return the first transcript |
| `POST /api/calls/{call_id}/answer` | Mark the call connected |
| `POST /api/calls/{call_id}/respond` | Save confirm, cancel, reschedule, wrong-key, or no-answer |
| `POST /api/calls/{call_id}/detail/start` | Ask the three detail questions |
| `POST /api/calls/{call_id}/detail/extract` | Extract structured customer details |
| `POST /api/calls/{call_id}/rag` | Answer from FAQ/price context or route to a human |
| `POST /api/schedule/build` | Build tomorrow's technician schedule |
| `POST /api/graph/run` | Run the LangGraph state graph |

The booking platform should call `POST /api/calls/start` when a visit is
eligible for confirmation. It should send the `visitId`, customer, and
scheduled slot in the integration payload; the current text demo uses a
deterministic `caseNumber`.

## Webhooks

| Event | Direction | Payload |
| --- | --- | --- |
| `visit.confirmed` | Agent -> platform | `visitId`, `technicianId`, `slot`, reason |
| `visit.cancelled` | Agent -> platform | `visitId`, opt-out flag, reason |
| `visit.reschedule_requested` | Agent -> platform | `visitId`, requested slot |
| `human.handoff_required` | Agent -> platform | `visitId`, category, reason |
| `schedule.updated` | Agent -> platform | run ID, allocation, summary |

The platform should verify webhook signatures, use idempotency keys, and
persist the agent run ID to avoid duplicate updates.

## Database Tables

### Supabase / PostgreSQL

- `customers` - customer identity and preferred language
- `visits` - booked visit, appliance, technician, and time
- `technicians` - active technicians and specialties
- `waiting_list` - customers waiting for an exact freed slot
- `call_responses` - normalized call response
- `call_events` - every call state transition
- `extracted_details` - structured detail-agent JSON
- `final_schedule` - final technician allocation
- `decision_logs` - decision and one-line reason
- `opt_outs` - respected do-not-call requests

The unique `(technician_id, slot_start)` constraint on `final_schedule`
prevents double booking.

### MongoDB Atlas

- `callDocuments` - transcript and event history
- `scheduleRuns` - complete schedule-run snapshot
- `decisionLogs` - human-handoff and urgent decision documents

## Failure Handling

| Failure | Handling |
| --- | --- |
| Backend unavailable | Retry with exponential backoff; preserve the booking webhook |
| Database write fails | Return a clear API error; do not claim the visit was updated |
| Duplicate webhook | Use the booking platform's event ID as an idempotency key |
| Invalid customer key | Log `invalid_input`; ask once to retry |
| No answer | Store `no_answer`; queue a retry |
| RAG miss | Say the answer is unknown and route to a human |
| Urgent safety issue | Route immediately to a human; do not schedule automatically |
| Conflict | Keep the second request unresolved and route to a human |
| LangSmith unavailable | Continue the agent run; tracing failure must not block a call |

## Security and Deployment

- Keep Supabase service-role and MongoDB credentials in server environment
  variables.
- Use HTTPS for every platform webhook.
- Keep customer phone numbers masked in demo UI.
- Do not expose database credentials to Next.js browser code.
- Deploy FastAPI from `backend/Dockerfile` and Next.js from `frontend/`.
