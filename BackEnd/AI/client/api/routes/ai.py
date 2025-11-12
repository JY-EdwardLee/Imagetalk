from fastapi import APIRouter, HTTPException
from schema.message_schema import ResponseMessage, RequestMessage, TranslateRequest, TranslateResponse
from fastapi import status
from services.schedule_ai import make_schedule, transform_meeting_transcript
import asyncio
from services.translate import translate_text


router = APIRouter()

@router.post("/schedule_ai",
        summary="LLM을 통한 스케줄 생성",
        response_model=ResponseMessage,
        status_code=status.HTTP_201_CREATED,
        tags=["ai"])
async def ai(
    messageRequest : RequestMessage,
):

    payload = transform_meeting_transcript(messageRequest.dialogue, messageRequest.project_id, messageRequest.user_id)
    result = await make_schedule(payload)
    if result:
        return ResponseMessage(message="일정 생성이 완료되었습니다.")
    else:
        return ResponseMessage(message="일정 생성에 실패했습니다.")


@router.post("/translate_ai",
        summary="번역 PAPAGO API 호출",
        response_model=TranslateResponse,
        status_code=status.HTTP_200_OK,
        tags=["translate"])
async def translate(
    messageRequest : TranslateRequest,
):
    result = translate_text(messageRequest.text, messageRequest.source, messageRequest.target)
    
    if result:
        message = TranslateResponse(
            message=result['translatedText'],
            source=messageRequest.source,
            target=messageRequest.target,
            message_id=messageRequest.message_id
        )
        return message
    else:
        raise HTTPException(status_code=500, detail="번역에 실패했습니다.")