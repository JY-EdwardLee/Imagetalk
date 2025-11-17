from fastapi import APIRouter, HTTPException
from schema.message_schema import ResponseMessage, RequestMessage, TranslateRequest, TranslateResponse, BatchTranslateRequest, BatchTranslateResponse
from fastapi import status
from services.schedule_ai import make_schedule, transform_meeting_transcript
import asyncio
from services.translate import translate_text, translate_text_async
import json
import logging

router = APIRouter()

@router.post("/schedule_ai",
        summary="LLM을 통한 스케줄 생성",
        response_model=ResponseMessage,
        status_code=status.HTTP_201_CREATED,
        tags=["ai"])
async def ai(
    messageRequest : RequestMessage,
):
    logging.info("일정 생성을 시작합니다.")
    payload = transform_meeting_transcript(messageRequest.dialogue, messageRequest.project_id, messageRequest.user_id)
    result, parsed = await make_schedule(payload)
    logging.info("일정 생성을 완료했습니다.")
    if parsed:
        response = ResponseMessage(
            message = parsed['message']
        )
    else:
        response = ResponseMessage(
            message = "일정 생성이 완료되었습니다."
        )
    if result:
        return response
    else:
        raise HTTPException(status_code=500, detail="일정 생성에 실패했습니다.")

@router.post("/translate_ai",
        summary="번역 PAPAGO API 호출",
        response_model=TranslateResponse,
        status_code=status.HTTP_200_OK,
        tags=["translate"])
async def translate(
    messageRequest : TranslateRequest,
):
    result = await translate_text(messageRequest.text, messageRequest.source, messageRequest.target)
    
    if result:
        message = TranslateResponse(
            text=messageRequest.text,
            message=result['translatedText'],
            source=messageRequest.source,
            target=messageRequest.target,
            message_id=messageRequest.message_id if messageRequest.message_id else None # optional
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
    # 병렬 비동기 번역 작업 생성
    tasks = [
        translate_text_async(text, messageRequest.source, messageRequest.target)
        for text in messageRequest.texts
    ]
    
    # 모든 작업을 병렬로 실행 (예외 발생 시에도 계속 진행)
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    translated_messages = []
    failed_indices = []
    
    # 결과 처리
    for i, result in enumerate(results):
        if isinstance(result, Exception):
            # 예외가 발생한 경우
            translated_messages.append(f"[번역 오류] {messageRequest.texts[i]}")
            failed_indices.append(i)
        elif result is None:
            # 번역 실패한 경우
            translated_messages.append(f"[번역 실패] {messageRequest.texts[i]}")
            failed_indices.append(i)
        else:
            # 번역 성공한 경우
            translated_messages.append(result['translatedText'])
    
    # 모든 번역이 실패한 경우에만 에러 발생
    if len(failed_indices) == len(messageRequest.texts):
        raise HTTPException(status_code=500, detail="모든 텍스트 번역에 실패했습니다.")
    
    return BatchTranslateResponse(
        messages=translated_messages,
        source=messageRequest.source,
        target=messageRequest.target,
        message_ids=messageRequest.message_ids
    )

# @router.post("/test-batch",
#         summary="동기 배치 번역 (성능 비교용)",
#         response_model=BatchTranslateResponse,
#         status_code=status.HTTP_200_OK,
#         tags=["translate"])
# async def test_batch_sync(
#     messageRequest: BatchTranslateRequest,
# ):
#     translated_messages = []
#     failed_indices = []
    
#     # 순차적으로 동기 함수 호출 (기존 방식)
#     for i, text in enumerate(messageRequest.texts):
#         try:
#             result = translate_text(text, messageRequest.source, messageRequest.target)
#             if result:
#                 translated_messages.append(result['translatedText'])
#             else:
#                 translated_messages.append(f"[번역 실패] {text}")
#                 failed_indices.append(i)
#         except Exception as e:
#             translated_messages.append(f"[번역 오류] {text}")
#             failed_indices.append(i)
    
#     # 모든 번역이 실패한 경우에만 에러 발생
#     if len(failed_indices) == len(messageRequest.texts):
#         raise HTTPException(status_code=500, detail="모든 텍스트 번역에 실패했습니다.")
    
#     return BatchTranslateResponse(
#         messages=translated_messages,
#         source=messageRequest.source,
#         target=messageRequest.target,
#         message_ids=messageRequest.message_ids
#     )