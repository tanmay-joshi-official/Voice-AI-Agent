# LangSmith Setup

The backend loads tracing configuration before app imports. The calling agent uses `@traceable` for start, answer, and response runs.
The detail agent and RAG layer use traced extraction and answer runs.
The decision graph uses `decision-agent-build` and
`decision-agent-handoff`.

The setup supports modern `LANGSMITH_*` variables and legacy `LANGCHAIN_*`
variables. Tracing is disabled unless `LANGSMITH_TRACING=true`.

Each agent run receives:

- `case:<case number>` tag
- `outcome:<outcome>` tag
- `caseNumber` metadata
- `outcome` metadata

RAG success and RAG miss runs use distinct outcome tags so a human-handoff
miss is easy to find in LangSmith.

Set `LANGSMITH_API_KEY` to a real key before running the demo. The current
environment template uses `replace-me` and cannot create a real LangSmith
trace.

Decision runs use `case:<number>`, `agent:decision`, and
`outcome:<outcome>` tags. A default schedule build produces one successful
`decision-agent-build` trace and one `decision-agent-handoff` trace because
the demo includes urgent, vague, and RAG-miss cases.

