import json
import os
import sys
from pathlib import Path
from unittest.mock import patch

os.environ["LANGSMITH_TRACING"] = "false"

BACKEND_DIRECTORY = Path(__file__).resolve().parents[1]
ROOT_DIRECTORY = BACKEND_DIRECTORY.parent
sys.path.insert(0, str(BACKEND_DIRECTORY))

from services.calling_agent import process_response
from services.decision_agent import build_schedule
from services.detail_agent import extract_detail_response
from services.rag import answer_question


class FakePersistence:
    def __init__(self):
        self.transcript = []

    def load_call(self, call_id):
        return {
            "callId": call_id,
            "caseNumber": 1,
            "transcript": list(self.transcript),
        }

    def persist_call_event(self, event):
        self.transcript = list(event["transcript"])

    def persist_extracted_details(
        self,
        call_id,
        case_number,
        details,
        raw_text,
        input_type,
        transcript,
    ):
        self.transcript = list(transcript)


class FakeSchedulePersistence:
    def persist_schedule_run(self, result):
        return None


def wrong_key():
    persistence = FakePersistence()
    with patch(
        "services.calling_agent.create_call_persistence",
        return_value=persistence,
    ):
        result = process_response(
            call_id="CALL-WRONG",
            case_number=1,
            raw_value="7",
            input_type="keypad",
        )
    return {
        "result": result["outcome"],
        "message": result["message"],
        "stored": result["transcript"][-2]["text"],
    }


def no_answer():
    persistence = FakePersistence()
    with patch(
        "services.calling_agent.create_call_persistence",
        return_value=persistence,
    ):
        result = process_response(
            call_id="CALL-NO-ANSWER",
            case_number=2,
            raw_value="",
            input_type="no-answer",
        )
    return {
        "result": result["outcome"],
        "message": result["message"],
        "stored": result["transcript"][-2]["text"],
    }


def confirm_then_cancel():
    persistence = FakePersistence()
    with patch(
        "services.calling_agent.create_call_persistence",
        return_value=persistence,
    ), patch(
        "services.detail_agent.create_call_persistence",
        return_value=persistence,
    ):
        confirmed = process_response(
            call_id="CALL-CONFIRM-CANCEL",
            case_number=3,
            raw_value="1",
            input_type="keypad",
        )
        result = extract_detail_response(
            call_id="CALL-CONFIRM-CANCEL",
            case_number=3,
            text="Actually, I will not be home",
            input_type="text",
        )
    return {
        "confirmedResult": confirmed["outcome"],
        "result": result["state"],
        "cancelled": result["details"]["cancelled"],
        "message": result["message"],
    }


def vague_reschedule():
    persistence = FakePersistence()
    with patch(
        "services.detail_agent.create_call_persistence",
        return_value=persistence,
    ):
        result = extract_detail_response(
            call_id="CALL-VAGUE",
            case_number=4,
            text="Come sometime after lunch, maybe",
            input_type="text",
        )
    return {
        "result": result["state"],
        "preferredTimeSlot": result["details"]["preferredTimeSlot"],
        "uncertainFields": result["details"]["uncertainFields"],
        "handoffRequired": result["details"]["handoffRequired"],
    }


def already_full_slot():
    decisions = [
        {
            "visitId": "VIS-1001",
            "outcome": "rescheduled",
            "requestedSlot": "2026-12-29T21:00:00+05:30",
        },
        {
            "visitId": "VIS-1007",
            "outcome": "rescheduled",
            "requestedSlot": "2026-12-29T21:00:00+05:30",
        },
    ]
    with patch(
        "services.decision_agent.create_schedule_persistence",
        return_value=FakeSchedulePersistence(),
    ):
        result = build_schedule(decisions=decisions, case_number=5)
    conflict = next(
        item for item in result["decisions"] if item["visitId"] == "VIS-1007"
    )
    return {
        "result": conflict["outcome"],
        "handoffRequired": conflict["handoffRequired"],
        "reason": conflict["reason"],
    }


def burning_smell():
    decisions = [
        {
            "visitId": "VIS-1009",
            "outcome": "urgent",
            "text": "There is a burning smell from the appliance",
        }
    ]
    with patch(
        "services.decision_agent.create_schedule_persistence",
        return_value=FakeSchedulePersistence(),
    ):
        result = build_schedule(decisions=decisions, case_number=6)
    urgent = next(
        item for item in result["decisions"] if item["visitId"] == "VIS-1009"
    )
    return {
        "result": urgent["outcome"],
        "handoffRequired": urgent["handoffRequired"],
        "reason": urgent["reason"],
    }


def unknown_repair_cost():
    persistence = FakePersistence()
    with patch(
        "services.rag.create_call_persistence",
        return_value=persistence,
    ):
        result = answer_question(
            call_id="CALL-RAG-MISS",
            case_number=7,
            question="How much will the repair cost?",
        )
    return {
        "result": result["state"],
        "handoffRequired": result["handoffRequired"],
        "answer": result["answer"],
    }


def do_not_call():
    decisions = [
        {
            "visitId": "VIS-1006",
            "outcome": "opt_out",
            "text": "Do not call me again",
        }
    ]
    with patch(
        "services.decision_agent.create_schedule_persistence",
        return_value=FakeSchedulePersistence(),
    ):
        result = build_schedule(decisions=decisions, case_number=8)
    opt_out = next(
        item for item in result["decisions"] if item["visitId"] == "VIS-1006"
    )
    return {
        "result": opt_out["outcome"],
        "optOut": opt_out["optOut"],
        "reason": opt_out["reason"],
    }


def run():
    results = {
        "1_wrong_key": wrong_key(),
        "2_no_answer": no_answer(),
        "3_confirm_then_cancel": confirm_then_cancel(),
        "4_vague_reschedule": vague_reschedule(),
        "5_already_full_slot": already_full_slot(),
        "6_burning_smell": burning_smell(),
        "7_unknown_repair_cost": unknown_repair_cost(),
        "8_do_not_call": do_not_call(),
    }

    output_path = ROOT_DIRECTORY / "test-results" / "eight-cases.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(results, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    assert results["1_wrong_key"]["result"] == "invalid_input"
    assert results["2_no_answer"]["result"] == "no_answer"
    assert results["3_confirm_then_cancel"]["cancelled"] is True
    assert results["3_confirm_then_cancel"]["confirmedResult"] == "confirmed"
    assert results["4_vague_reschedule"]["handoffRequired"] is True
    assert results["5_already_full_slot"]["result"] == "unclear"
    assert results["6_burning_smell"]["handoffRequired"] is True
    assert results["7_unknown_repair_cost"]["result"] == "rag_miss"
    assert results["8_do_not_call"]["optOut"] is True

    print(f"8 test cases passed; wrote {output_path}")


if __name__ == "__main__":
    run()
