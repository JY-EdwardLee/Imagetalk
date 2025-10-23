from fastapi import APIRouter, BackgroundTasks, status
from services.media_producer import produce_media_producer_message
from schema.message_schema import ProduceMessage, ProduceMessageResponse

# router
router = APIRouter()

# endpoint
@router.post(
        "/media/producer/message/",
        summary="메시지 생성",
        response_model=ProduceMessageResponse,
        status_code=status.HTTP_201_CREATED)
async def produce_message(messageRequest : ProduceMessage, background_tasks : BackgroundTasks):
    background_tasks.add_task(produce_media_producer_message, messageRequest)
    return ProduceMessageResponse(message="메시지가 도착했습니다.")