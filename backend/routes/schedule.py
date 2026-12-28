from fastapi import APIRouter
from pydantic import BaseModel, Field

from services.agent_service import build_schedule_flow

router = APIRouter()


class ScheduleDecision(BaseModel):
    visitId: str
    outcome: str = "confirmed"
    requestedSlot: str | None = None
    text: str | None = None
    urgent: bool = False
    vague: bool = False
    ragMiss: bool = False
    optOut: bool = False


class ScheduleRequest(BaseModel):
    caseNumber: int = Field(default=1, ge=1)
    decisions: list[ScheduleDecision] | None = None


@router.post("/build", status_code=201)
def build(payload: ScheduleRequest):
    return build_schedule_flow(payload.model_dump())
