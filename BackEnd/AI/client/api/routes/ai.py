from fastapi import APIRouter
from schema.message_schema import ResponseMessage, RequestMessage
from fastapi import status
from services.schedule_ai import make_schedule, transform_meeting_transcript
import asyncio


router = APIRouter()

@router.post("/schedule_ai",
        summary="LLM을 통한 스케줄 생성",
        response_model=ResponseMessage,
        status_code=status.HTTP_201_CREATED)
async def ai(
    messageRequest : RequestMessage,
):

    payload = transform_meeting_transcript(messageRequest.dialogue, messageRequest.project_id, messageRequest.user_id)
    result = await make_schedule(payload)
    if result:
        return ResponseMessage(message="일정 생성이 완료되었습니다.")
    else:
        return ResponseMessage(message="일정 생성에 실패했습니다.")