from fastapi import APIRouter
from pydantic import BaseModel, Field

from services.agent_service import (
    answer_calling_flow,
    receive_call_response,
    start_calling_flow,
)

router = APIRouter()


class StartCallRequest(BaseModel):
    caseNumber: int = Field(ge=1)
    retryOf: str | None = None


class AnswerCallRequest(BaseModel):
    caseNumber: int = Field(ge=1)


class CallResponseRequest(BaseModel):
    caseNumber: int = Field(ge=1)
    rawValue: str = ""
    inputType: str = "keypad"


@router.post("/start", status_code=201)
def start(payload: StartCallRequest):
    return start_calling_flow(payload.model_dump())


@router.post("/{call_id}/answer")
def answer(call_id: str, payload: AnswerCallRequest):
    return answer_calling_flow(call_id, payload.model_dump())


@router.post("/{call_id}/respond", status_code=202)
def respond(call_id: str, payload: CallResponseRequest):
    return receive_call_response(call_id, payload.model_dump())

