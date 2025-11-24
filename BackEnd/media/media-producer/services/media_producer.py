import logging
from fastapi import HTTPException
from schema.message_schema import ProduceMessage
from services.kafka_singleton import kafka_producer_singleton
from core.config import config

logger = logging.getLogger(__name__)

# producer 메시지 생성
def produce_media_producer_message(produce_message: ProduceMessage):
    """
    미디어 프로듀서 메시지 생성 및 전송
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

# message_id 업데이트하는 메시지 생성
def produce_update_message_id_message(file_name: str, message_id: int, type: str = "update_message_id"):
    try:
        # Pydantic 모델을 dict로 변환
        message_dict = {"file_name": file_name, "message_id": message_id, "type": type}
        
        # 싱글톤 Producer를 사용하여 메시지 전송
        kafka_producer_singleton.send_message(
            topic=config.KAFKA_TOPIC,
            message={'message': message_dict}
        )
        
        logger.info(f"메시지 전송 성공: {message_dict.get('file_name', 'unknown')}")
        
    except Exception as e:
        logger.error(f"메시지 전송 실패: {e}")
        raise HTTPException(status_code=500, detail=f"메시지 전송 실패: {str(e)}")