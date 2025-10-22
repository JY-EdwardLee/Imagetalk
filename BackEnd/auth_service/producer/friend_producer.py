"""
친구 요청 이벤트를 Kafka로 발행하는 Producer
"""

import json
import logging
from typing import Dict, Any
from kafka import KafkaProducer
from kafka.errors import KafkaError
from config import settings

logger = logging.getLogger(__name__)


class FriendRequestProducer:
    """친구 요청 이벤트를 Kafka로 발행하는 클래스"""
    
    def __init__(self):
        """Kafka Producer 초기화"""
        self.producer = None
        self.topic = settings.KAFKA_FRIEND_REQUEST_TOPIC
        
    def _get_producer(self) -> KafkaProducer:
        """Kafka Producer 인스턴스 생성 (싱글톤 패턴)"""
        if self.producer is None:
            try:
                self.producer = KafkaProducer(
                    bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
                    value_serializer=lambda v: json.dumps(v).encode('utf-8'),
                    acks='all',  # 모든 복제본 확인
                    retries=3,   # 재시도 횟수
                    max_in_flight_requests_per_connection=1  # 순서 보장
                )
                logger.info(f"Kafka Producer 초기화 완료: {settings.KAFKA_BOOTSTRAP_SERVERS}")
            except KafkaError as e:
                logger.error(f"Kafka Producer 초기화 실패: {e}")
                raise
        return self.producer
    
    async def send_friend_request(
        self,
        user_id: str,
        friend_id: str,
        additional_data: Dict[str, Any] = None
    ) -> bool:
        """
        친구 추가 요청 이벤트를 Kafka로 발행
        
        Args:
            user_id: 요청을 보내는 사용자 ID
            friend_id: 친구로 추가할 사용자 ID
            additional_data: 추가 메타데이터
            
        Returns:
            bool: 메시지 발행 성공 여부
        """
        try:
            producer = self._get_producer()
            
            # 메시지 페이로드 구성
            message = {
                "event_type": "friend_request",
                "user_id": user_id,
                "friend_id": friend_id,
                "timestamp": None,  # Kafka가 자동으로 타임스탬프 추가
            }
            
            if additional_data:
                message.update(additional_data)
            
            # Kafka로 메시지 발행
            future = producer.send(self.topic, value=message)
            
            # 메시지 전송 완료 대기 (동기식)
            record_metadata = future.get(timeout=10)
            
            logger.info(
                f"친구 요청 이벤트 발행 완료 - "
                f"Topic: {record_metadata.topic}, "
                f"Partition: {record_metadata.partition}, "
                f"Offset: {record_metadata.offset}"
            )
            
            return True
            
        except KafkaError as e:
            logger.error(f"친구 요청 이벤트 발행 실패: {e}")
            return False
        except Exception as e:
            logger.error(f"예상치 못한 오류 발생: {e}")
            return False
    
    async def send_friend_accept(
        self,
        user_id: str,
        friend_id: str,
        request_id: str = None
    ) -> bool:
        """
        친구 요청 수락 이벤트를 Kafka로 발행
        
        Args:
            user_id: 요청을 수락한 사용자 ID
            friend_id: 요청을 보낸 사용자 ID
            request_id: 원본 요청 ID (옵션)
            
        Returns:
            bool: 메시지 발행 성공 여부
        """
        try:
            producer = self._get_producer()
            
            message = {
                "event_type": "friend_accept",
                "user_id": user_id,
                "friend_id": friend_id,
                "request_id": request_id,
            }
            
            future = producer.send(self.topic, value=message)
            record_metadata = future.get(timeout=10)
            
            logger.info(f"친구 수락 이벤트 발행 완료 - Offset: {record_metadata.offset}")
            return True
            
        except Exception as e:
            logger.error(f"친구 수락 이벤트 발행 실패: {e}")
            return False
    
    async def send_friend_reject(
        self,
        user_id: str,
        friend_id: str,
        request_id: str = None
    ) -> bool:
        """
        친구 요청 거절 이벤트를 Kafka로 발행
        
        Args:
            user_id: 요청을 거절한 사용자 ID
            friend_id: 요청을 보낸 사용자 ID
            request_id: 원본 요청 ID (옵션)
            
        Returns:
            bool: 메시지 발행 성공 여부
        """
        try:
            producer = self._get_producer()
            
            message = {
                "event_type": "friend_reject",
                "user_id": user_id,
                "friend_id": friend_id,
                "request_id": request_id,
            }
            
            future = producer.send(self.topic, value=message)
            record_metadata = future.get(timeout=10)
            
            logger.info(f"친구 거절 이벤트 발행 완료 - Offset: {record_metadata.offset}")
            return True
            
        except Exception as e:
            logger.error(f"친구 거절 이벤트 발행 실패: {e}")
            return False
    
    def close(self):
        """Kafka Producer 연결 종료"""
        if self.producer:
            self.producer.close()
            logger.info("Kafka Producer 연결 종료")


# 싱글톤 인스턴스
friend_producer = FriendRequestProducer()

