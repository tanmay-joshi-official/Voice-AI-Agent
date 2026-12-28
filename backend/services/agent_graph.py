from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from services.calling_agent import classify_response
from services.decision_agent import build_schedule
from services.detail_agent import extract_details
from services.rag import find_answer


class AgentGraphState(TypedDict, total=False):
    case_number: int
    call_response: str
    detail_text: str | None
    rag_question: str | None
    decisions: list[dict] | None
    call_outcome: str
    detail_result: dict | None
    rag_result: dict | None
    schedule_result: dict | None
    handoff: dict | None


def calling_node(state):
    _, outcome = classify_response(
        state.get("call_response", ""),
        "keypad",
    )
    return {"call_outcome": outcome}


def detail_node(state):
    return {
        "detail_result": extract_details(
            state.get("detail_text") or "",
            "text",
        )
    }


def rag_node(state):
    return {
        "rag_result": find_answer(
            state.get("rag_question") or "",
        )
    }


def decision_node(state):
    return {
        "schedule_result": build_schedule(
            decisions=state.get("decisions"),
            case_number=state.get("case_number", 1),
        )
    }


def human_handoff_node(state):
    reason = "The graph route requires human review."
    if state.get("detail_result", {}).get("handoffRequired"):
        reason = "Detail extraction is incomplete or uncertain."
    elif state.get("rag_result", {}).get("handoffRequired"):
        reason = "The RAG knowledge base did not contain the answer."
    elif state.get("call_outcome") in {"invalid_input", "no_answer"}:
        reason = f"Calling outcome '{state['call_outcome']}' requires review."

    return {
        "handoff": {
            "required": True,
            "reason": reason,
            "outcome": "human_handoff",
        }
    }


def route_after_call(state):
    if state.get("rag_question"):
        return "rag"
    if state.get("call_outcome") in {"confirmed", "reschedule_requested"}:
        return "detail"
    if state.get("call_outcome") == "cancelled":
        return "decision"
    return "human"


def route_after_detail(state):
    detail = state.get("detail_result") or {}
    if detail.get("handoffRequired"):
        return "human"
    return "decision"


def route_after_rag(state):
    rag = state.get("rag_result") or {}
    if rag.get("handoffRequired"):
        return "human"
    return "decision"


def build_agent_graph():
    builder = StateGraph(AgentGraphState)
    builder.add_node("calling", calling_node)
    builder.add_node("detail", detail_node)
    builder.add_node("rag", rag_node)
    builder.add_node("decision", decision_node)
    builder.add_node("human", human_handoff_node)

    builder.add_edge(START, "calling")
    builder.add_conditional_edges(
        "calling",
        route_after_call,
        {
            "detail": "detail",
            "rag": "rag",
            "decision": "decision",
            "human": "human",
        },
    )
    builder.add_conditional_edges(
        "detail",
        route_after_detail,
        {
            "decision": "decision",
            "human": "human",
        },
    )
    builder.add_conditional_edges(
        "rag",
        route_after_rag,
        {
            "decision": "decision",
            "human": "human",
        },
    )
    builder.add_edge("decision", END)
    builder.add_edge("human", END)
    return builder.compile()


AGENT_GRAPH = build_agent_graph()


def run_agent_graph(payload):
    return AGENT_GRAPH.invoke(
        {
            "case_number": payload["caseNumber"],
            "call_response": payload.get("callResponse", ""),
            "detail_text": payload.get("detailText"),
            "rag_question": payload.get("ragQuestion"),
            "decisions": payload.get("decisions"),
        }
    )
