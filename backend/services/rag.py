import json
import re
from datetime import datetime, timezone
from pathlib import Path

from langsmith import traceable

from database.persistence import create_call_persistence
from services.langchain_prompts import format_rag_prompt

DATA_DIRECTORY = Path(__file__).resolve().parents[1] / "mock-data"


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def load_knowledge():
    with (DATA_DIRECTORY / "faqs.json").open(encoding="utf-8") as faq_file:
        faqs = json.load(faq_file)
    with (DATA_DIRECTORY / "price-list.json").open(encoding="utf-8") as price_file:
        prices = json.load(price_file)
    return faqs, prices


def rag_trace_extra(case_number, outcome):
    return {
        "tags": [
            f"case:{case_number}",
            "agent:rag",
            f"outcome:{outcome}",
        ],
        "metadata": {
            "caseNumber": case_number,
            "outcome": outcome,
        },
    }


def normalized(text):
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def find_answer(question):
    faqs, prices = load_knowledge()
    normalized_question = normalized(question)
    format_rag_prompt(
        question,
        json.dumps({"faqs": faqs, "prices": prices}, ensure_ascii=False),
    )

    faq_keywords = {
        "FAQ-1": ("home",),
        "FAQ-2": ("before", "technician"),
        "FAQ-3": ("reschedule", "visit"),
    }
    for faq in faqs:
        keywords = faq_keywords.get(faq["id"], ())
        if keywords and all(keyword in normalized_question for keyword in keywords):
            return {
                "answer": faq["answer"],
                "source": faq["id"],
                "sourceType": "faq",
                "handoffRequired": False,
                "outcome": "rag_success",
            }

    asks_cost = any(
        word in normalized_question
        for word in ("cost", "price", "charge", "charges")
    )
    if asks_cost:
        if "visit" in normalized_question:
            price = next(
                item for item in prices if item["service"] == "Visit charge"
            )
            return {
                "answer": (
                    f"The visit charge is ₹{price['priceInr']}. "
                    f"{price['note']}."
                ),
                "source": "Visit charge",
                "sourceType": "price-list",
                "handoffRequired": False,
                "outcome": "rag_success",
            }

        service_aliases = [
            ("air conditioner", "Air conditioner inspection"),
            ("ac", "Air conditioner inspection"),
            ("refrigerator", "Refrigerator inspection"),
            ("fridge", "Refrigerator inspection"),
        ]
        for alias, service in service_aliases:
            if alias in normalized_question:
                price = next(
                    item for item in prices if item["service"] == service
                )
                return {
                    "answer": (
                        f"The {service.lower()} charge is ₹{price['priceInr']}. "
                        f"{price['note']}."
                    ),
                    "source": service,
                    "sourceType": "price-list",
                    "handoffRequired": False,
                    "outcome": "rag_success",
                }

    return {
        "answer": (
            "I do not know that from the available FAQ or price list. "
            "A human will review this question."
        ),
        "source": None,
        "sourceType": None,
        "handoffRequired": True,
        "outcome": "rag_miss",
    }


@traceable(name="rag-answer")
def answer_question(
    call_id,
    case_number,
    question,
    langsmith_extra=None,
):
    result = find_answer(question)
    persistence = create_call_persistence()
    call = persistence.load_call(call_id)
    transcript = call["transcript"]
    transcript.append(
        {
            "speaker": "customer",
            "text": question,
            "createdAt": now_iso(),
        }
    )
    transcript.append(
        {
            "speaker": "agent",
            "text": result["answer"],
            "createdAt": now_iso(),
        }
    )

    event = {
        "callId": call_id,
        "caseNumber": case_number,
        "eventType": "rag_answered",
        "state": result["outcome"],
        "outcome": result["outcome"],
        "rawValue": question,
        "transcript": transcript,
        "metadata": {
            "source": result["source"],
            "sourceType": result["sourceType"],
            "handoffRequired": result["handoffRequired"],
        },
        "createdAt": now_iso(),
    }
    persistence.persist_call_event(event)

    return {
        "callId": call_id,
        "state": result["outcome"],
        "answer": result["answer"],
        "source": result["source"],
        "sourceType": result["sourceType"],
        "handoffRequired": result["handoffRequired"],
        "transcript": transcript,
        "trace": {
            "caseNumber": case_number,
            "outcome": result["outcome"],
        },
    }
