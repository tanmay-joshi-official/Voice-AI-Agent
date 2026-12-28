# Decision Agent

Build tomorrow's technician schedule.

- Fill freed slots from the waiting list.
- Send unclear or urgent cases to a human.
- Give one-line reason for every choice.
- Never double-book a technician slot.

The LangGraph state graph is in `backend/services/agent_graph.py`.
The deterministic scheduling implementation is in
`backend/services/decision_agent.py`.

