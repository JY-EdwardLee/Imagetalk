import json
import logging
from typing import Optional
from kafka import KafkaProducer
from core.config import config

logger = logging.getLogger(__name__)

class KafkaProducerSingleton:
    """
    KafkaProducer 싱글톤 클래스
    앱 생명주기 동안 하나의 Producer 인스턴스만 유지
    """
    _instance: Optional['KafkaProducerSingleton'] = None
    _producer: Optional[KafkaProducer] = None
    _initialized: bool = False
    
    def __new__(cls) -> 'KafkaProducerSingleton':
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not self._initialized:
            self._initialize_producer()
            self._initialized = True
    
    def _initialize_producer(self):
        """Producer 초기화"""
        try:
            logger.info("KafkaProducer 초기화 중...")
            self._producer = KafkaProducer(
                bootstrap_servers=config.KAFKA_BROKER_URL,
                value_serializer=lambda v: json.dumps(v).encode('utf-8'),
                client_id=config.PRODUCER_CLIENT_ID,
                # 성능 최적화 설정
                batch_size=16384,  # 배치 크기
                linger_ms=10,      # 배치 대기 시간
                buffer_memory=33554432,  # 버퍼 메모리
                max_request_size=1048576,  # 최대 요청 크기
                # 안정성 설정
                acks='all',        # 모든 replica 확인
                retries=3,         # 재시도 횟수
                retry_backoff_ms=100,  # 재시도 간격
            )
            logger.info("KafkaProducer 초기화 완료")
            
        except Exception as e:
            logger.error(f"KafkaProducer 초기화 실패: {e}")
            raise
    
    def get_producer(self) -> KafkaProducer:
        """Producer 인스턴스 반환"""
        if self._producer is None:
            raise RuntimeError("KafkaProducer가 초기화되지 않았습니다.")
        return self._producer
    
    def send_message(self, topic: str, message: dict):
        """메시지 전송"""
        try:
            producer = self.get_producer()
            future = producer.send(topic, message)
            producer.flush()  # 즉시 전송 보장
            return future
        except Exception as e:
            logger.error(f"메시지 전송 실패: {e}")
            raise
    
    def close(self):
        """Producer 종료"""
        if self._producer:
            logger.info("KafkaProducer 종료 중...")
            self._producer.close()
            self._producer = None
            logger.info("KafkaProducer 종료 완료")

# 전역 싱글톤 인스턴스
kafka_producer_singleton = KafkaProducerSingleton()
