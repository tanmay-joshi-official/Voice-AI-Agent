from services.calling_agent import (
    answer_call,
    classify_response,
    process_response,
    start_call,
    trace_extra,
)
from services.detail_agent import (
    detail_trace_extra,
    extract_detail_response,
    start_detail_agent,
)
from services.rag import answer_question, find_answer, rag_trace_extra
from services.decision_agent import build_schedule, decision_trace_extra
from services.agent_graph import run_agent_graph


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


def start_detail_flow(call_id: str, payload: dict):
    return start_detail_agent(
        call_id=call_id,
        case_number=payload["caseNumber"],
        langsmith_extra=detail_trace_extra(
            payload["caseNumber"],
            "detail_waiting",
        ),
    )


def extract_detail_flow(call_id: str, payload: dict):
    return extract_detail_response(
        call_id=call_id,
        case_number=payload["caseNumber"],
        text=payload["text"],
        input_type=payload.get("inputType", "text"),
        langsmith_extra=detail_trace_extra(
            payload["caseNumber"],
            "extraction",
        ),
    )


def answer_rag_flow(call_id: str, payload: dict):
    rag_outcome = find_answer(payload["question"])["outcome"]
    return answer_question(
        call_id=call_id,
        case_number=payload["caseNumber"],
        question=payload["question"],
        langsmith_extra=rag_trace_extra(
            payload["caseNumber"],
            rag_outcome,
        ),
    )


def build_schedule_flow(payload: dict):
    decisions = payload.get("decisions")
    return build_schedule(
        decisions=decisions,
        case_number=payload["caseNumber"],
        langsmith_extra=decision_trace_extra(
            payload["caseNumber"],
            "schedule_success",
        ),
    )


def run_agent_graph_flow(payload: dict):
    return run_agent_graph(payload)

