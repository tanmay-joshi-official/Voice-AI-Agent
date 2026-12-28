from fastapi import APIRouter

from services.agent_service import receive_call_response

router = APIRouter()


@router.post("/{call_id}/respond", status_code=202)
def respond(call_id: str, payload: dict):
    return receive_call_response(call_id, payload)

