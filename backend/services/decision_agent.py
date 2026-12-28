import json
import re
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from langsmith import traceable

from database.schedule_persistence import create_schedule_persistence

DATA_DIRECTORY = Path(__file__).resolve().parents[1] / "mock-data"


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def load_mock_data():
    with (DATA_DIRECTORY / "visits.json").open(encoding="utf-8") as file:
        visits = json.load(file)
    with (DATA_DIRECTORY / "technicians.json").open(encoding="utf-8") as file:
        technicians = json.load(file)
    with (DATA_DIRECTORY / "waiting-list.json").open(encoding="utf-8") as file:
        waiting_list = json.load(file)
    return visits, technicians, waiting_list


def decision_trace_extra(case_number, outcome):
    return {
        "tags": [
            f"case:{case_number}",
            "agent:decision",
            f"outcome:{outcome}",
        ],
        "metadata": {
            "caseNumber": case_number,
            "outcome": outcome,
        },
    }


def demo_decisions():
    return [
        {"visitId": "VIS-1001", "outcome": "confirmed"},
        {"visitId": "VIS-1002", "outcome": "cancelled"},
        {"visitId": "VIS-1003", "outcome": "confirmed"},
        {"visitId": "VIS-1004", "outcome": "confirmed"},
        {"visitId": "VIS-1005", "outcome": "cancelled"},
        {"visitId": "VIS-1006", "outcome": "opt_out"},
        {
            "visitId": "VIS-1007",
            "outcome": "rescheduled",
            "requestedSlot": "2026-12-29T21:00:00+05:30",
        },
        {
            "visitId": "VIS-1008",
            "outcome": "rag_miss",
            "text": "How much will the repair cost?",
        },
        {
            "visitId": "VIS-1009",
            "outcome": "urgent",
            "text": "There is a burning smell from the appliance",
        },
        {
            "visitId": "VIS-1010",
            "outcome": "unclear",
            "text": "Come sometime after lunch, maybe",
        },
    ]


def normalize_outcome(decision):
    outcome = decision.get("outcome", "confirmed").lower()
    text = (decision.get("text") or "").lower()

    if decision.get("optOut") or re.search(
        r"do\s+not\s+call|don't\s+call|stop\s+calling",
        text,
    ):
        return "opt_out"
    if decision.get("urgent") or re.search(
        r"burning\s+smell|smoke|fire|sparks?",
        text,
    ):
        return "urgent"
    if decision.get("ragMiss") or re.search(
        r"how\s+much|repair\s+cost|price",
        text,
    ):
        return "rag_miss"
    if decision.get("vague") or re.search(
        r"sometime|maybe|perhaps|after\s+lunch",
        text,
    ):
        return "unclear"
    if outcome in {
        "confirm",
        "confirmed",
        "confirm_visit",
    }:
        return "confirmed"
    if outcome in {"cancel", "cancelled", "cancel_visit"}:
        return "cancelled"
    if outcome in {"reschedule", "rescheduled", "reschedule_requested"}:
        return "rescheduled"
    if outcome in {"unclear", "vague", "human_handoff"}:
        return "unclear"
    if outcome in {"urgent", "safety"}:
        return "urgent"
    if outcome in {"rag_miss", "unknown_pricing"}:
        return "rag_miss"
    if outcome in {"opt_out", "do_not_call"}:
        return "opt_out"
    return "unclear"


def parse_slot(slot):
    if not slot:
        return None
    try:
        return datetime.fromisoformat(slot)
    except ValueError:
        return None


def slot_key(slot):
    parsed = parse_slot(slot)
    return parsed.isoformat() if parsed else None


def technician_supports(technician, appliance):
    return appliance.lower() in {
        specialty.lower() for specialty in technician["specialties"]
    }


def make_decision(visit, outcome, reason, requested_slot=None):
    return {
        "visitId": visit["visitId"],
        "customerName": visit["customerName"],
        "outcome": outcome,
        "decision": {
            "confirmed": "confirm",
            "cancelled": "cancel",
            "rescheduled": "reschedule",
            "unclear": "unclear",
            "urgent": "urgent",
            "rag_miss": "unclear",
            "opt_out": "cancel",
        }[outcome],
        "technicianId": visit["technicianId"],
        "slot": requested_slot or visit["scheduledAt"],
        "reason": reason,
        "handoffRequired": outcome in {
            "unclear",
            "urgent",
            "rag_miss",
        },
        "optOut": outcome == "opt_out",
    }


def make_schedule_row(
    visit,
    technician,
    slot,
    status,
    reason,
    source="visit",
    source_id=None,
):
    return {
        "visitId": visit["visitId"] if source == "visit" else None,
        "sourceId": source_id or visit["visitId"],
        "customerName": visit["customerName"],
        "technicianId": technician["technicianId"],
        "technicianName": technician["name"],
        "slot": slot,
        "status": status,
        "source": source,
        "reason": reason,
    }


def find_technician(technicians, technician_id):
    return next(
        technician
        for technician in technicians
        if technician["technicianId"] == technician_id
    )


def deterministic_waiting_fill(
    freed_slots,
    waiting_list,
    technicians,
    occupied,
):
    fills = []
    for freed in sorted(freed_slots, key=lambda item: (item["slot"], item["technicianId"])):
        waiting = next(
            (
                customer
                for customer in sorted(
                    waiting_list,
                    key=lambda item: item["waitingId"],
                )
                if slot_key(customer["preferredSlot"]) == slot_key(freed["slot"])
                and not any(
                    fill["sourceId"] == customer["waitingId"]
                    for fill in fills
                )
            ),
            None,
        )
        if not waiting:
            continue

        candidates = [
            technician
            for technician in sorted(
                technicians,
                key=lambda item: item["technicianId"],
            )
            if technician["active"]
            and technician_supports(technician, waiting["appliance"])
            and (
                technician["technicianId"] == freed["technicianId"]
                or (
                    technician["technicianId"],
                    slot_key(freed["slot"]),
                )
                not in occupied
            )
        ]
        if not candidates:
            continue

        technician = candidates[0]
        key = (technician["technicianId"], slot_key(freed["slot"]))
        if key in occupied:
            continue

        occupied.add(key)
        fills.append(
            {
                "visitId": None,
                "sourceId": waiting["waitingId"],
                "customerName": waiting["customerName"],
                "technicianId": technician["technicianId"],
                "technicianName": technician["name"],
                "slot": freed["slot"],
                "status": "booked",
                "source": "waiting_list",
                "reason": (
                    f"Filled freed slot with waiting customer "
                    f"{waiting['waitingId']}."
                ),
            }
        )
    return fills


@traceable(name="decision-agent-handoff")
def trace_handoff(case_number, reason, langsmith_extra=None):
    return {
        "caseNumber": case_number,
        "outcome": "human_handoff",
        "reason": reason,
    }


@traceable(name="decision-agent-build")
def build_schedule(
    decisions=None,
    case_number=1,
    langsmith_extra=None,
):
    visits, technicians, waiting_list = load_mock_data()
    requested_decisions = decisions or demo_decisions()
    decision_map = {
        item["visitId"]: item for item in requested_decisions
    }

    occupied = set()
    schedule = []
    decision_rows = []
    freed_slots = []
    handoffs = []
    opt_outs = []

    for visit in visits:
        technician = find_technician(technicians, visit["technicianId"])
        requested = decision_map.get(visit["visitId"], {})
        outcome = normalize_outcome(requested)
        requested_slot = requested.get("requestedSlot")

        if outcome == "confirmed":
            key = (visit["technicianId"], slot_key(visit["scheduledAt"]))
            if key in occupied:
                outcome = "unclear"
                reason = "The original technician slot conflicts with another visit."
            else:
                occupied.add(key)
                reason = "Confirmed visit kept in its original technician slot."
        elif outcome == "cancelled":
            reason = "Customer cancelled; original slot is available."
            freed_slots.append(
                {
                    "technicianId": visit["technicianId"],
                    "slot": visit["scheduledAt"],
                }
            )
        elif outcome == "rescheduled":
            parsed_requested = parse_slot(requested_slot)
            requested_key = (
                visit["technicianId"],
                slot_key(requested_slot),
            )
            if (
                parsed_requested
                and technician_supports(technician, visit["appliance"])
                and requested_key not in occupied
            ):
                occupied.add(requested_key)
                reason = (
                    "Rescheduled to the requested clear slot with the "
                    "original technician."
                )
            else:
                outcome = "unclear"
                reason = (
                    "Requested slot is missing, unsupported, or already "
                    "booked; routed to a human."
                )
            if outcome == "rescheduled":
                freed_slots.append(
                    {
                        "technicianId": visit["technicianId"],
                        "slot": visit["scheduledAt"],
                    }
                )
        elif outcome == "urgent":
            reason = (
                "Urgent safety issue detected; routed to a human immediately."
            )
        elif outcome == "rag_miss":
            reason = (
                "Unknown pricing question was not found in RAG; "
                "routed to a human."
            )
        elif outcome == "opt_out":
            reason = "Customer opt-out recorded; no further calls will be made."
            opt_outs.append(
                {
                    "visitId": visit["visitId"],
                    "customerName": visit["customerName"],
                    "reason": reason,
                }
            )
            freed_slots.append(
                {
                    "technicianId": visit["technicianId"],
                    "slot": visit["scheduledAt"],
                }
            )
        else:
            outcome = "unclear"
            reason = (
                "Customer response is unclear; routed to a human."
            )

        decision = make_decision(
            visit,
            outcome,
            reason,
            requested_slot if outcome == "rescheduled" else None,
        )
        decision_rows.append(decision)

        if outcome == "confirmed":
            schedule.append(
                make_schedule_row(
                    visit,
                    technician,
                    visit["scheduledAt"],
                    "booked",
                    reason,
                )
            )
        elif outcome == "rescheduled":
            schedule.append(
                make_schedule_row(
                    visit,
                    technician,
                    requested_slot,
                    "booked",
                    reason,
                )
            )
        elif outcome == "cancelled":
            schedule.append(
                make_schedule_row(
                    visit,
                    technician,
                    visit["scheduledAt"],
                    "cancelled",
                    reason,
                )
            )
        elif outcome == "opt_out":
            schedule.append(
                make_schedule_row(
                    visit,
                    technician,
                    visit["scheduledAt"],
                    "opt_out",
                    reason,
                )
            )
        else:
            schedule.append(
                make_schedule_row(
                    visit,
                    technician,
                    visit["scheduledAt"],
                    "blocked",
                    reason,
                )
            )
            handoffs.append(
                {
                    "visitId": visit["visitId"],
                    "customerName": visit["customerName"],
                    "outcome": outcome,
                    "reason": reason,
                }
            )

    waiting_fills = deterministic_waiting_fill(
        freed_slots,
        waiting_list,
        technicians,
        occupied,
    )
    schedule.extend(waiting_fills)

    schedule.sort(
        key=lambda row: (
            parse_slot(row["slot"]) or datetime.max.replace(tzinfo=timezone.utc),
            row["technicianId"],
            row["sourceId"],
        )
    )

    if handoffs:
        trace_handoff(
            case_number,
            "; ".join(item["reason"] for item in handoffs),
            langsmith_extra=decision_trace_extra(
                case_number,
                "human_handoff",
            ),
        )

    summary = {
        "confirmed": sum(
            1 for item in decision_rows if item["outcome"] == "confirmed"
        ),
        "cancelled": sum(
            1 for item in decision_rows if item["outcome"] == "cancelled"
        ),
        "rescheduled": sum(
            1 for item in decision_rows if item["outcome"] == "rescheduled"
        ),
        "human_handoff": len(handoffs),
        "opt_out": len(opt_outs),
        "waiting_fills": len(waiting_fills),
    }

    run_id = f"RUN-{uuid4().hex[:12]}"
    result = {
        "runId": run_id,
        "createdAt": now_iso(),
        "decisions": decision_rows,
        "schedule": schedule,
        "handoffs": handoffs,
        "optOuts": opt_outs,
        "summary": summary,
        "trace": {
            "caseNumber": case_number,
            "outcome": "schedule_success",
        },
    }

    create_schedule_persistence().persist_schedule_run(result)
    return result
