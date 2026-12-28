# Detail Agent

Follow up only with customers who confirm or reschedule.

Extract:
- appliance problem
- address landmark
- preferred time slot
- language (`en`, `hi`, or `mixed`)
- confidence from 0 to 1

Accept free text or speech in Hindi or English. Preserve uncertain details instead of guessing.

The runtime prompt and Pydantic structured-output parser are in
`backend/services/langchain_prompts.py`. The deterministic fallback is in
`backend/services/detail_agent.py`; an optional Gemini free-tier model call
can replace the fallback when `GOOGLE_API_KEY` is configured.

