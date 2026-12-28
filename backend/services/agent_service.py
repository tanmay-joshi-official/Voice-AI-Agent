from services.calling_agent import (
    answer_call,
    classify_response,
    process_response,
    start_call,
    trace_extra,
)


def receive_call_response(call_id: str, payload: dict):
    _, outcome = classify_response(
        payload.get("rawValue", ""),
        payload.get("inputType", "keypad"),
    )
    return process_response(
        call_id=call_id,
        case_number=payload["caseNumber"],
        raw_value=payload.get("rawValue", ""),
        input_type=payload.get("inputType", "keypad"),
        langsmith_extra=trace_extra(
            payload["caseNumber"],
            outcome,
        ),
    )


def start_calling_flow(payload: dict):
    return start_call(
        case_number=payload["caseNumber"],
        retry_of=payload.get("retryOf"),
        langsmith_extra=trace_extra(payload["caseNumber"], "ringing"),
    )


def answer_calling_flow(call_id: str, payload: dict):
    return answer_call(
        call_id=call_id,
        case_number=payload["caseNumber"],
        langsmith_extra=trace_extra(
            payload["caseNumber"],
            "waiting_for_response",
        ),
    )

