from fastapi import APIRouter
from schema.message_schema import ResponseMessage, RequestMessage
from fastapi import status
from fastapi import BackgroundTasks
from services.schedule_ai import make_schedule, transform_meeting_transcript

router = APIRouter()

@router.post("/schedule_ai",
        summary="LLM을 통한 스케줄 생성",
        response_model=ResponseMessage,
        status_code=status.HTTP_201_CREATED)
def ai(
    messageRequest : RequestMessage,
    background_tasks: BackgroundTasks = BackgroundTasks(),
):

    payload = transform_meeting_transcript(messageRequest.dialogue, messageRequest.project_id, messageRequest.user_id)
    background_tasks.add_task(make_schedule, payload)
    return ResponseMessage(message="AI")