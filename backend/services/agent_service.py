from config.langsmith import create_trace_metadata


def receive_call_response(call_id: str, payload: dict):
    # TODO(Prompt 2): Route the response through the LangGraph calling agent.
    return {
        "callId": call_id,
        "status": "received",
        "response": payload,
        "trace": create_trace_metadata("calling-agent", "receive-call-response"),
    }

