from fastapi import APIRouter
from pydantic import BaseModel, Field

from services.agent_service import (
    answer_calling_flow,
    answer_rag_flow,
    extract_detail_flow,
    receive_call_response,
    start_calling_flow,
    start_detail_flow,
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


class DetailRequest(BaseModel):
    caseNumber: int = Field(ge=1)


class DetailExtractRequest(BaseModel):
    caseNumber: int = Field(ge=1)
    text: str = Field(min_length=1)
    inputType: str = "text"


class RagRequest(BaseModel):
    caseNumber: int = Field(ge=1)
    question: str = Field(min_length=1)


@router.post("/start", status_code=201)
def start(payload: StartCallRequest):
    return start_calling_flow(payload.model_dump())


@router.post("/{call_id}/answer")
def answer(call_id: str, payload: AnswerCallRequest):
    return answer_calling_flow(call_id, payload.model_dump())


@router.post("/{call_id}/respond", status_code=202)
def respond(call_id: str, payload: CallResponseRequest):
    return receive_call_response(call_id, payload.model_dump())


@router.post("/{call_id}/detail/start", status_code=201)
def detail_start(call_id: str, payload: DetailRequest):
    return start_detail_flow(call_id, payload.model_dump())


@router.post("/{call_id}/detail/extract")
def detail_extract(call_id: str, payload: DetailExtractRequest):
    return extract_detail_flow(call_id, payload.model_dump())


@router.post("/{call_id}/rag")
def rag(call_id: str, payload: RagRequest):
    return answer_rag_flow(call_id, payload.model_dump())

