from fastapi import APIRouter, BackgroundTasks, status
from services.schedule_producer import (
    produce_schedule_message, 
    create_schedule_metadata, 
    produce_test_message,
    create_update_request,
    create_schedule_update_metadata,
    produce_schedule_update_message,
    create_schedule_delete_metadata,
    produce_schedule_delete_message
)
from schema.message_schema import RequestMessage, ResponseMessage

# router
router = APIRouter()

# endpoint
@router.post(
        "/api/schedule/producer/message/",
        summary="스케줄 생성",
        response_model=ResponseMessage,
        status_code=status.HTTP_201_CREATED)
async def produce_message(
    messageRequest : RequestMessage,
    background_tasks: BackgroundTasks = BackgroundTasks(),
):
    # 메타데이터 생성 (service로 분리)
    produce_message = create_schedule_metadata(messageRequest)
    
    # 메타데이터를 kafka로 전송
    background_tasks.add_task(produce_schedule_message, produce_message=produce_message)
    return ResponseMessage(message="일정이 성공적으로 등록됐습니다.")

@router.put(
        "/api/schedule/producer/message/{schedule_id}",
        summary="스케줄 수정",
        response_model=ResponseMessage,
        status_code=status.HTTP_200_OK)
async def update_schedule_message(
    schedule_id: int,
    messageRequest : RequestMessage,
    background_tasks: BackgroundTasks = BackgroundTasks(),
):
    # UpdateRequestMessage 생성 (service로 분리)
    update_request = create_update_request(schedule_id, messageRequest)
    
    # 수정 메타데이터 생성 (service로 분리)
    update_produce_message = create_schedule_update_metadata(update_request)
    
    # 수정 메타데이터를 kafka로 전송
    background_tasks.add_task(produce_schedule_update_message, update_produce_message=update_produce_message)
    return ResponseMessage(message="일정이 성공적으로 수정됐습니다.")

@router.delete(
        "/api/schedule/producer/message/{schedule_id}",
        summary="스케줄 삭제",
        response_model=ResponseMessage,
        status_code=status.HTTP_200_OK)
async def delete_schedule_message(
    schedule_id: int,
    background_tasks: BackgroundTasks = BackgroundTasks(),
):
    # 삭제 메타데이터 생성 (service로 분리)
    delete_produce_message = create_schedule_delete_metadata(schedule_id)
    
    # 삭제 메타데이터를 kafka로 전송
    background_tasks.add_task(produce_schedule_delete_message, delete_produce_message=delete_produce_message)
    return ResponseMessage(message="일정이 성공적으로 삭제됐습니다.")

@router.post("/api/schedule/producer/test/", summary="테스트")
async def test(background_tasks: BackgroundTasks = BackgroundTasks()):
    background_tasks.add_task(produce_test_message, test_message={"message" : "test"})
    return {"message": "test"}