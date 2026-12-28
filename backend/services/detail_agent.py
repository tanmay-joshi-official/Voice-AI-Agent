import re
from datetime import datetime, timezone

from langsmith import traceable

from database.persistence import create_call_persistence
from services.langchain_model import extract_details_with_langchain

DETAIL_QUESTIONS = [
    "What problem is the appliance having?",
    "What address landmark should the technician use?",
    "What preferred time slot works for you?",
]

APPLIANCES = {
    "fridge": "fridge",
    "refrigerator": "refrigerator",
    "ac": "air conditioner",
    "air conditioner": "air conditioner",
    "washing machine": "washing machine",
    "microwave": "microwave",
    "dishwasher": "dishwasher",
}

HINDI_WORDS = {
    "mera",
    "meri",
    "hai",
    "nahi",
    "nahin",
    "ka",
    "ke",
    "ki",
    "pas",
    "paas",
    "baje",
    "sham",
    "shaam",
    "subah",
    "dopahar",
    "ghar",
    "frij",
}

VAGUE_TIME_MARKERS = (
    "maybe",
    "sometime",
    "after lunch",
    "lunch",
    "perhaps",
    "around",
    "probably",
    "शायद",
    "कभी",
    "के बाद",
)


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def detail_trace_extra(case_number, outcome):
    return {
        "tags": [
            f"case:{case_number}",
            "agent:detail",
            f"outcome:{outcome}",
        ],
        "metadata": {
            "caseNumber": case_number,
            "outcome": outcome,
        },
    }


def detect_language(text):
    has_devanagari = bool(re.search(r"[ऀ-ॿ]", text))
    normalized = text.lower()
    hindi_markers = [
        word
        for word in HINDI_WORDS
        if re.search(rf"\b{re.escape(word)}\b", normalized)
    ]
    has_english = bool(re.search(r"[a-zA-Z]", text))

    if has_devanagari or hindi_markers:
        if has_english:
            return "mixed"
        return "hi"
    return "en"


def extract_appliance_problem(text):
    normalized = text.strip()
    if not normalized:
        return "missing"

    problem = re.split(
        r"\b(?:near|landmark|address|time|at|after|before|around|by)\b"
        r"|के\s+पास|पास|लैंडमार्क|पता|समय|बजे|के बाद",
        normalized,
        maxsplit=1,
        flags=re.IGNORECASE,
    )[0]
    problem = re.split(r"[;,]", problem, maxsplit=1)[0].strip(" .")

    if not problem:
        return "missing"

    appliance_match = next(
        (
            appliance
            for appliance in sorted(APPLIANCES, key=len, reverse=True)
            if re.search(rf"\b{re.escape(appliance)}\b", normalized, re.IGNORECASE)
        ),
        None,
    )
    if appliance_match:
        return problem

    if re.search(
        r"\b(?:not|no|leak|noise|smell|burn|broken|issue|problem|cooling|heating)\b"
        r"|नहीं|नही|लीक|गंध|जल|समस्या|खराब",
        normalized,
        re.IGNORECASE,
    ):
        return problem

    return "missing"


def extract_landmark(text):
    patterns = [
        r"\b(?:near|landmark|address)\s*:?\s*([^,;]+)",
        r"\b(?:behind|opposite|beside)\s+([^,;]+)",
        r"(?:के\s+पास|पास)\s*:?\s*([^,;]+)",
        r"([^,;]+?)\s+(?:के\s+पास|पास)",
    ]

    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            landmark = match.group(1).strip(" .")
            if landmark:
                return landmark

    return "missing"


def extract_time_slot(text):
    patterns = [
        r"\bafter\s+lunch\b",
        r"(?:सुबह|दोपहर|शाम)\s+\d{1,2}\s*(?:बजे|baje)",
        r"(?:सुबह|दोपहर|शाम)\s*(?:के बाद|बाद)",
        r"\b(?:kal|aaj|today|tomorrow)\s+(?:subah|morning|dopahar|sham|evening|afternoon)\b",
        r"\b(?:time|slot|preferred time)\s*:?\s*([^,;]+)",
        r"\b(?:after|before|around|at)\s+([^,;]+)",
        r"\b(?:morning|afternoon|evening|night)\b",
        r"\d{1,2}(?::\d{2})?\s*(?:am|pm|baje|बजे)",
        r"(?:कल|आज)\s*(?:सुबह|दोपहर|शाम)",
        r"(?:सुबह|दोपहर|शाम)",
    ]

    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            value = match.group(0).strip(" .")
            if match.groups() and pattern.startswith(
                r"\b(?:time|slot|preferred time)"
            ):
                value = match.group(1).strip(" .")
            elif match.groups() and pattern.startswith(
                r"\b(?:after|before|around|at)"
            ):
                value = match.group(0).strip(" .")
            if value:
                return value

    return "missing"


def is_vague(text):
    normalized = text.lower()
    return any(marker in normalized for marker in VAGUE_TIME_MARKERS)


def is_cancellation(text):
    normalized = text.lower()
    return (
        "not be home" in normalized
        or "won't be home" in normalized
        or "will not be home" in normalized
        or "घर पर नहीं" in normalized
        or "घर पे नहीं" in normalized
        or "घर पर नही" in normalized
    )


def build_missing_details():
    return {
        "applianceProblem": "missing",
        "addressLandmark": "missing",
        "preferredTimeSlot": "missing",
        "language": "en",
        "confidence": 0,
        "uncertainFields": [],
        "missingFields": [
            "applianceProblem",
            "addressLandmark",
            "preferredTimeSlot",
        ],
        "route": "human_handoff",
        "handoffRequired": True,
        "cancelled": False,
    }


@traceable(name="detail-agent-extract")
def extract_details(text, input_type="text", langsmith_extra=None):
    normalized = text.strip()
    if is_cancellation(normalized):
        details = build_missing_details()
        details.update(
            {
                "language": detect_language(normalized),
                "confidence": 0.95,
                "route": "cancel",
                "handoffRequired": False,
                "cancelled": True,
                "inputType": input_type,
            }
        )
        return details

    details = build_missing_details()
    model_details = extract_details_with_langchain(normalized)
    if model_details:
        details.update(model_details)
        details["missingFields"] = [
            field
            for field in (
                "applianceProblem",
                "addressLandmark",
                "preferredTimeSlot",
            )
            if details[field] == "missing"
        ]
        details["uncertainFields"] = []
        if is_vague(normalized):
            details["uncertainFields"].append("preferredTimeSlot")
        details["handoffRequired"] = bool(
            details["missingFields"] or details["uncertainFields"]
        )
        details["route"] = (
            "human_handoff"
            if details["handoffRequired"]
            else "detail_complete"
        )
        details["cancelled"] = False
        details["inputType"] = input_type
        return details

    details["language"] = detect_language(normalized)
    details["applianceProblem"] = extract_appliance_problem(normalized)
    details["addressLandmark"] = extract_landmark(normalized)
    details["preferredTimeSlot"] = extract_time_slot(normalized)

    details["missingFields"] = [
        field
        for field in (
            "applianceProblem",
            "addressLandmark",
            "preferredTimeSlot",
        )
        if details[field] == "missing"
    ]

    details["uncertainFields"] = []
    if is_vague(normalized):
        details["uncertainFields"].append("preferredTimeSlot")

    confidence = 0.95
    confidence -= 0.18 * len(details["missingFields"])
    confidence -= 0.12 * len(details["uncertainFields"])
    details["confidence"] = round(max(0.1, confidence), 2)

    details["handoffRequired"] = bool(
        details["missingFields"] or details["uncertainFields"]
    )
    details["route"] = (
        "human_handoff" if details["handoffRequired"] else "detail_complete"
    )
    details["cancelled"] = False
    details["inputType"] = input_type
    return details


def make_event(call_id, case_number, event_type, state, transcript, outcome, metadata):
    return {
        "callId": call_id,
        "caseNumber": case_number,
        "eventType": event_type,
        "state": state,
        "outcome": outcome,
        "rawValue": None,
        "transcript": transcript,
        "metadata": metadata,
        "createdAt": now_iso(),
    }


@traceable(name="detail-agent-start")
def start_detail_agent(call_id, case_number, langsmith_extra=None):
    persistence = create_call_persistence()
    call = persistence.load_call(call_id)
    transcript = call["transcript"]
    transcript.append(
        {
            "speaker": "agent",
            "text": " ".join(DETAIL_QUESTIONS),
            "createdAt": now_iso(),
        }
    )
    event = make_event(
        call_id,
        case_number,
        "detail_started",
        "detail_waiting",
        transcript,
        "detail_waiting",
        {"questions": DETAIL_QUESTIONS},
    )
    persistence.persist_call_event(event)

    return {
        "callId": call_id,
        "state": "detail_waiting",
        "questions": DETAIL_QUESTIONS,
        "transcript": transcript,
    }


@traceable(name="detail-agent-extract-response")
def extract_detail_response(
    call_id,
    case_number,
    text,
    input_type="text",
    langsmith_extra=None,
):
    persistence = create_call_persistence()
    call = persistence.load_call(call_id)
    transcript = call["transcript"]
    transcript.append(
        {
            "speaker": "customer",
            "text": text,
            "createdAt": now_iso(),
        }
    )

    details = extract_details(
        text,
        input_type,
        langsmith_extra=detail_trace_extra(
            case_number,
            "extraction",
        ),
    )

    if details["cancelled"]:
        message = "You said you will not be home. I have routed this as a cancellation."
    elif details["route"] == "human_handoff":
        message = "Some details are unclear. A human will follow up."
    else:
        message = "I have captured the appliance details."

    transcript.append(
        {
            "speaker": "agent",
            "text": message,
            "createdAt": now_iso(),
        }
    )

    persistence.persist_extracted_details(
        call_id,
        case_number,
        details,
        text,
        input_type,
        transcript,
    )

    event = make_event(
        call_id,
        case_number,
        "detail_extracted",
        details["route"],
        transcript,
        details["route"],
        {
            "inputType": input_type,
            "missingFields": details["missingFields"],
            "uncertainFields": details["uncertainFields"],
        },
    )
    persistence.persist_call_event(event)

    return {
        "callId": call_id,
        "state": details["route"],
        "details": details,
        "message": message,
        "transcript": transcript,
        "trace": {
            "caseNumber": case_number,
            "outcome": details["route"],
        },
    }
