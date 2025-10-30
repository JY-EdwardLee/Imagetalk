from fastapi import APIRouter, BackgroundTasks, status
from services.schedule_producer import produce_schedule_message, create_schedule_metadata, produce_test_message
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

@router.post("/api/schedule/message/update", summary="스케줄 수정")
async def produce_message(
    messageRequest : RequestMessage,
    background_tasks: BackgroundTasks = BackgroundTasks(),
):
    # 메타데이터 생성 (service로 분리)
    produce_message = create_schedule_metadata(messageRequest)
    
    # 메타데이터를 kafka로 전송
    background_tasks.add_task(produce_schedule_message, produce_message=produce_message)
    return ResponseMessage(message="일정이 성공적으로 수정됐습니다.")


@router.post("/api/schedule/producer/test/", summary="테스트")
async def test(background_tasks: BackgroundTasks = BackgroundTasks()):
    background_tasks.add_task(produce_test_message, test_message={"message" : "test"})
    return {"message": "test"}