import json
import logging
from kafka import KafkaConsumer
from kafka.errors import KafkaError
from config import settings

logger = logging.getLogger(__name__)


class FriendRequestConsumer:
    """친구 추가 요청을 처리하는 Kafka Consumer"""
    
    def __init__(self):
        self.consumer = None
        self._initialize_consumer()
    
    def _initialize_consumer(self):
        """Kafka Consumer 초기화"""
        try:
            self.consumer = KafkaConsumer(
                settings.KAFKA_FRIEND_REQUEST_TOPIC,
                bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
                group_id=settings.KAFKA_CONSUMER_GROUP,
                value_deserializer=lambda m: json.loads(m.decode('utf-8')),
                key_deserializer=lambda k: k.decode('utf-8') if k else None,
                auto_offset_reset='earliest',  # 가장 오래된 메시지부터 읽기
                enable_auto_commit=True,
                auto_commit_interval_ms=1000
            )
            logger.info("Kafka Consumer 초기화 성공")
        except KafkaError as e:
            logger.error(f"Kafka Consumer 초기화 실패: {e}")
            self.consumer = None
    
    def process_message(self, message):
        """메시지 처리 로직"""
        try:
            event_type = message.get("event_type")
            
            if event_type == "friend_request":
                user_id = message.get("user_id")
                friend_id = message.get("friend_id")
                timestamp = message.get("timestamp")
                
                logger.info(f"친구 추가 요청 수신 - From: {user_id}, To: {friend_id}")
                
                # TODO: 친구 추가 로직 구현
                # 1. DB에 친구 요청 저장
                # 2. 알림 발송
                # 3. 관련 서비스에 이벤트 전파 등
                
                logger.info(f"친구 추가 요청 처리 완료")
            else:
                logger.warning(f"알 수 없는 이벤트 타입: {event_type}")
        
        except Exception as e:
            logger.error(f"메시지 처리 중 오류 발생: {e}")
    
    def start(self):
        """Consumer 시작 및 메시지 수신"""
        if not self.consumer:
            logger.error("Kafka Consumer가 초기화되지 않았습니다.")
            return
        
        logger.info("Kafka Consumer 시작 - 메시지 수신 대기 중...")
        
        try:
            for message in self.consumer:
                logger.debug(
                    f"메시지 수신 - Topic: {message.topic}, "
                    f"Partition: {message.partition}, "
                    f"Offset: {message.offset}, "
                    f"Key: {message.key}"
                )
                self.process_message(message.value)
        
        except KeyboardInterrupt:
            logger.info("Consumer 중단됨")
        except KafkaError as e:
            logger.error(f"메시지 수신 중 오류: {e}")
        finally:
            self.close()
    
    def close(self):
        """Consumer 종료"""
        if self.consumer:
            self.consumer.close()
            logger.info("Kafka Consumer 종료")


def start_consumer():
    """
    Kafka Consumer를 시작하는 헬퍼 함수
    별도 프로세스나 스레드에서 실행하는 것을 권장
    """
    consumer = FriendRequestConsumer()
    consumer.start()


if __name__ == "__main__":
    # Consumer를 직접 실행할 때 사용
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    start_consumer()

