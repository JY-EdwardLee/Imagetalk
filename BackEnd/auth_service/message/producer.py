import json
import logging
from kafka import KafkaProducer
from kafka.errors import KafkaError
from config import settings

logger = logging.getLogger(__name__)


class FriendRequestProducer:
    """친구 추가 요청을 위한 Kafka Producer"""
    
    def __init__(self):
        self.producer = None
        self._initialize_producer()
    
    def _initialize_producer(self):
        """Kafka Producer 초기화"""
        try:
            self.producer = KafkaProducer(
                bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
                value_serializer=lambda v: json.dumps(v).encode('utf-8'),
                key_serializer=lambda k: k.encode('utf-8') if k else None,
                acks='all',  # 모든 replica가 메시지를 받을 때까지 대기
                retries=3,
                max_in_flight_requests_per_connection=1
            )
            logger.info("Kafka Producer 초기화 성공")
        except KafkaError as e:
            logger.error(f"Kafka Producer 초기화 실패: {e}")
            self.producer = None
    
    def send_message(self, topic: str, key: str, value: dict):
        """Kafka 토픽으로 메시지 전송"""
        if not self.producer:
            logger.warning("Kafka Producer가 초기화되지 않았습니다.")
            return False
        
        try:
            future = self.producer.send(topic, key=key, value=value)
            # 전송 완료 대기 (동기 방식)
            record_metadata = future.get(timeout=10)
            logger.info(
                f"메시지 전송 성공 - Topic: {record_metadata.topic}, "
                f"Partition: {record_metadata.partition}, "
                f"Offset: {record_metadata.offset}"
            )
            return True
        except KafkaError as e:
            logger.error(f"메시지 전송 실패: {e}")
            return False
    
    def close(self):
        """Producer 종료"""
        if self.producer:
            self.producer.close()
            logger.info("Kafka Producer 종료")


# 싱글톤 인스턴스
_producer = FriendRequestProducer()


async def send_friend_request_event(user_id: str, friend_id: str) -> bool:
    """
    친구 추가 요청 이벤트를 Kafka로 전송
    
    Args:
        user_id: 요청을 보낸 사용자 ID
        friend_id: 친구 추가할 대상 사용자 ID
    
    Returns:
        bool: 전송 성공 여부
    """
    message = {
        "event_type": "friend_request",
        "user_id": user_id,
        "friend_id": friend_id,
        "timestamp": None  # TODO: 현재 시간 추가
    }
    
    return _producer.send_message(
        topic=settings.KAFKA_FRIEND_REQUEST_TOPIC,
        key=user_id,
        value=message
    )


def close_producer():
    """Producer 종료 함수"""
    _producer.close()

