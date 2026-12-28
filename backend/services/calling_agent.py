from datetime import datetime, timezone
from uuid import uuid4

from langsmith import traceable

from database.persistence import create_call_persistence

CALL_PROMPT = (
    "Press 1 to confirm tomorrow's visit, "
    "2 to cancel, 3 to reschedule."
)

VALID_RESPONSES = {
    "1": {
        "state": "confirmed",
        "outcome": "confirmed",
        "message": "Your visit is confirmed for tomorrow.",
    },
    "2": {
        "state": "cancelled",
        "outcome": "cancelled",
        "message": "Your visit has been cancelled.",
    },
    "3": {
        "state": "reschedule_requested",
        "outcome": "reschedule_requested",
        "message": "Your reschedule request has been sent to the detail agent.",
    },
}


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def trace_extra(case_number, outcome=None):
    tags = [f"case:{case_number}", "agent:calling"]
    if outcome:
        tags.append(f"outcome:{outcome}")
    return {
        "tags": tags,
        "metadata": {
            "caseNumber": case_number,
            "outcome": outcome,
        },
    }


def classify_response(raw_value, input_type):
    if input_type == "no-answer":
        return "no_answer", "no_answer"
    if raw_value in VALID_RESPONSES:
        result = VALID_RESPONSES[raw_value]
        return result["state"], result["outcome"]
    return "invalid_input", "invalid_input"


def make_event(
    call_id,
    case_number,
    event_type,
    state,
    transcript,
    outcome=None,
    raw_value=None,
    metadata=None,
):
    return {
        "callId": call_id,
        "caseNumber": case_number,
        "eventType": event_type,
        "state": state,
        "outcome": outcome,
        "rawValue": raw_value,
        "transcript": transcript,
        "metadata": metadata or {},
        "createdAt": now_iso(),
    }


@traceable(name="calling-agent-start")
def start_call(case_number, retry_of=None, langsmith_extra=None):
    call_id = f"CALL-{uuid4().hex[:12]}"
    transcript = [
        {
            "speaker": "agent",
            "text": "Hello, this is the repair desk calling about tomorrow's visit.",
            "createdAt": now_iso(),
        },
        {
            "speaker": "agent",
            "text": CALL_PROMPT,
            "createdAt": now_iso(),
        },
    ]
    event = make_event(
        call_id,
        case_number,
        "call_started",
        "ringing",
        transcript,
        metadata={"retryOf": retry_of},
    )
    create_call_persistence().persist_call_event(event)

    return {
        "callId": call_id,
        "state": "ringing",
        "prompt": CALL_PROMPT,
        "transcript": transcript,
        "trace": {
            "caseNumber": case_number,
            "outcome": "ringing",
        },
    }


@traceable(name="calling-agent-answer")
def answer_call(call_id, case_number, langsmith_extra=None):
    persistence = create_call_persistence()
    call = persistence.load_call(call_id)
    transcript = call["transcript"]
    transcript.append(
        {
            "speaker": "system",
            "text": "Call connected.",
            "createdAt": now_iso(),
        }
    )
    event = make_event(
        call_id,
        case_number,
        "call_answered",
        "waiting_for_response",
        transcript,
    )
    persistence.persist_call_event(event)

    return {
        "callId": call_id,
        "state": "waiting_for_response",
        "prompt": CALL_PROMPT,
        "transcript": transcript,
    }


@traceable(name="calling-agent-response")
def process_response(
    call_id,
    case_number,
    raw_value,
    input_type="keypad",
    langsmith_extra=None,
):
    persistence = create_call_persistence()
    call = persistence.load_call(call_id)
    transcript = call["transcript"]

    state, outcome = classify_response(raw_value, input_type)

    if input_type == "no-answer":
        message = "No answer received. The call will be retried later."
        transcript.append(
            {
                "speaker": "system",
                "text": "No answer received.",
                "createdAt": now_iso(),
            }
        )
    elif outcome != "invalid_input":
        result = VALID_RESPONSES[raw_value]
        outcome = result["outcome"]
        state = result["state"]
        message = result["message"]
        transcript.append(
            {
                "speaker": "customer",
                "text": f"Pressed {raw_value}.",
                "createdAt": now_iso(),
            }
        )
    else:
        message = "That key was not valid. Please press 1, 2, or 3."
        transcript.append(
            {
                "speaker": "customer",
                "text": f"Pressed invalid key {raw_value}.",
                "createdAt": now_iso(),
            }
        )

    transcript.append(
        {
            "speaker": "agent",
            "text": message,
            "createdAt": now_iso(),
        }
    )

    event = make_event(
        call_id,
        case_number,
        "response_received",
        state,
        transcript,
        outcome=outcome,
        raw_value=raw_value,
        metadata={"inputType": input_type},
    )
    persistence.persist_call_event(event)

    ended_event = make_event(
        call_id,
        case_number,
        "call_ended",
        "ended",
        transcript,
        outcome=outcome,
        raw_value=raw_value,
        metadata={"inputType": input_type},
    )
    persistence.persist_call_event(ended_event)

    return {
        "callId": call_id,
        "state": state,
        "callState": "ended",
        "outcome": outcome,
        "message": message,
        "transcript": transcript,
        "trace": {
            "caseNumber": case_number,
            "outcome": outcome,
        },
    }
