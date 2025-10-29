import logging
from datetime import datetime
from fastapi import HTTPException
from schema.message_schema import ProduceMessage, RequestMessage
from services.kafka_singleton import kafka_producer_singleton
from core.config import config

logger = logging.getLogger(__name__)

def create_schedule_metadata(request_message: RequestMessage) -> ProduceMessage:
    """
    스케줄 메타데이터 생성
    RequestMessage를 받아서 ProduceMessage로 변환
    """
    try:
        current_time = datetime.now()
        
        produce_message = ProduceMessage(
            project_id=request_message.project_id,
            user_id=request_message.user_id,
            name=request_message.name,
            description=request_message.description,
            start_date=request_message.start_date,
            end_date=request_message.end_date,
            created_at=current_time,
            updated_at=current_time
        )
        
        logger.info(f"스케줄 메타데이터 생성 완료: {produce_message.name}")
        return produce_message
        
    except Exception as e:
        logger.error(f"메타데이터 생성 실패: {e}")
        raise HTTPException(status_code=500, detail=f"메타데이터 생성 실패: {str(e)}")

# producer 메시지 생성
def produce_schedule_message(produce_message: ProduceMessage):
    """
    스케줄 프로듀서 메시지 생성 및 전송
    싱글톤 패턴을 사용하여 성능 최적화
    """
    try:
        # Pydantic 모델을 dict로 변환
        message_dict = produce_message.model_dump(mode='json')
        
        # 싱글톤 Producer를 사용하여 메시지 전송
        kafka_producer_singleton.send_message(
            topic=config.KAFKA_TOPIC,
            message={'message': message_dict}
        )
        
        logger.info(f"메시지 전송 성공: {message_dict.get('file_name', 'unknown')}")
        
    except Exception as e:
        logger.error(f"메시지 전송 실패: {e}")
        raise HTTPException(status_code=500, detail=f"메시지 전송 실패: {str(e)}")

def produce_test_message(test_message: dict):
    """
    테스트용 메시지 전송
    dict 형태의 간단한 메시지를 전송
    """
    try:
        # 싱글톤 Producer를 사용하여 메시지 전송
        kafka_producer_singleton.send_message(
            topic=config.KAFKA_TOPIC,
            message=test_message
        )
        
        logger.info(f"테스트 메시지 전송 성공: {test_message}")
        
    except Exception as e:
        logger.error(f"테스트 메시지 전송 실패: {e}")
        raise HTTPException(status_code=500, detail=f"테스트 메시지 전송 실패: {str(e)}")
