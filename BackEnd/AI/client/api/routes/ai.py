from fastapi import APIRouter, HTTPException
from schema.message_schema import ResponseMessage, RequestMessage, TranslateRequest, TranslateResponse, BatchTranslateRequest, BatchTranslateResponse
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

@router.post("/translate_batch",
        summary="배치 번역 PAPAGO API 호출",
        response_model=BatchTranslateResponse,
        status_code=status.HTTP_200_OK,
        tags=["translate"])
async def translate_batch(
    messageRequest: BatchTranslateRequest,
):
    translated_messages = []
    failed_indices = []
    
    # 각 텍스트를 순차적으로 번역
    for i, text in enumerate(messageRequest.texts):
        try:
            result = translate_text(text, messageRequest.source, messageRequest.target)
            if result:
                translated_messages.append(result['translatedText'])
            else:
                translated_messages.append(f"[번역 실패] {text}")
                failed_indices.append(i)
        except Exception as e:
            translated_messages.append(f"[번역 오류] {text}")
            failed_indices.append(i)
    
    # 모든 번역이 실패한 경우에만 에러 발생
    if len(failed_indices) == len(messageRequest.texts):
        raise HTTPException(status_code=500, detail="모든 텍스트 번역에 실패했습니다.")
    
    return BatchTranslateResponse(
        messages=translated_messages,
        source=messageRequest.source,
        target=messageRequest.target,
        message_ids=messageRequest.message_ids
    )