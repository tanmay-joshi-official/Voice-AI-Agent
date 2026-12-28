from fastapi import APIRouter
from pydantic import BaseModel, Field

from services.agent_service import run_agent_graph_flow

router = APIRouter()


class GraphRequest(BaseModel):
    caseNumber: int = Field(default=1, ge=1)
    callResponse: str = ""
    detailText: str | None = None
    ragQuestion: str | None = None
    decisions: list[dict] | None = None


@router.post("/run", status_code=201)
def run(payload: GraphRequest):
    return run_agent_graph_flow(payload.model_dump())
