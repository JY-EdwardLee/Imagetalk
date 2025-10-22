"""
친구 요청 이벤트를 Kafka에서 소비하는 Consumer
다른 서비스에서 발행한 친구 관련 이벤트를 처리합니다.
"""

import json
import logging
import asyncio
from typing import Dict, Any, Callable
from kafka import KafkaConsumer
from kafka.errors import KafkaError
from config import settings

logger = logging.getLogger(__name__)


class FriendRequestConsumer:
    """친구 요청 이벤트를 Kafka에서 소비하는 클래스"""
    
    def __init__(self):
        """Kafka Consumer 초기화"""
        self.consumer = None
        self.topic = settings.KAFKA_FRIEND_REQUEST_TOPIC
        self.group_id = settings.KAFKA_CONSUMER_GROUP
        self.running = False
        self.handlers = {}
        
    def _get_consumer(self) -> KafkaConsumer:
        """Kafka Consumer 인스턴스 생성"""
        if self.consumer is None:
            try:
                self.consumer = KafkaConsumer(
                    self.topic,
                    bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
                    group_id=self.group_id,
                    value_deserializer=lambda m: json.loads(m.decode('utf-8')),
                    auto_offset_reset='earliest',  # 처음부터 메시지 읽기
                    enable_auto_commit=True,       # 자동 오프셋 커밋
                    auto_commit_interval_ms=1000,  # 1초마다 커밋
                )
                logger.info(
                    f"Kafka Consumer 초기화 완료 - "
                    f"Topic: {self.topic}, Group: {self.group_id}"
                )
            except KafkaError as e:
                logger.error(f"Kafka Consumer 초기화 실패: {e}")
                raise
        return self.consumer
    
    def register_handler(self, event_type: str, handler: Callable):
        """
        특정 이벤트 타입에 대한 핸들러 등록
        
        Args:
            event_type: 이벤트 타입 (예: 'friend_request', 'friend_accept')
            handler: 이벤트를 처리할 비동기 함수
        """
        self.handlers[event_type] = handler
        logger.info(f"핸들러 등록 완료: {event_type}")
    
    async def process_message(self, message: Dict[str, Any]):
        """
        수신한 메시지 처리
        
        Args:
            message: Kafka에서 수신한 메시지
        """
        try:
            event_type = message.get("event_type")
            
            if not event_type:
                logger.warning(f"이벤트 타입이 없는 메시지: {message}")
                return
            
            # 등록된 핸들러가 있으면 실행
            handler = self.handlers.get(event_type)
            if handler:
                await handler(message)
            else:
                logger.warning(f"핸들러가 등록되지 않은 이벤트: {event_type}")
                
        except Exception as e:
            logger.error(f"메시지 처리 중 오류 발생: {e}, 메시지: {message}")
    
    async def start(self):
        """
        Consumer 시작 (백그라운드에서 메시지 수신)
        """
        try:
            consumer = self._get_consumer()
            self.running = True
            
            logger.info(f"Kafka Consumer 시작: {self.topic}")
            
            # 메시지 수신 루프
            while self.running:
                # poll을 비동기로 실행하기 위해 run_in_executor 사용
                messages = await asyncio.get_event_loop().run_in_executor(
                    None, lambda: consumer.poll(timeout_ms=1000)
                )
                
                for topic_partition, records in messages.items():
                    for record in records:
                        logger.info(
                            f"메시지 수신 - "
                            f"Topic: {record.topic}, "
                            f"Partition: {record.partition}, "
                            f"Offset: {record.offset}"
                        )
                        await self.process_message(record.value)
                
                # CPU 사용률 감소를 위한 짧은 대기
                await asyncio.sleep(0.1)
                
        except Exception as e:
            logger.error(f"Consumer 실행 중 오류 발생: {e}")
            self.running = False
    
    def stop(self):
        """Consumer 중지"""
        self.running = False
        if self.consumer:
            self.consumer.close()
            logger.info("Kafka Consumer 연결 종료")


# 기본 이벤트 핸들러 예시
async def handle_friend_request(message: Dict[str, Any]):
    """
    친구 요청 이벤트 핸들러
    
    Args:
        message: 친구 요청 메시지
    """
    user_id = message.get("user_id")
    friend_id = message.get("friend_id")
    
    logger.info(f"친구 요청 수신: {user_id} -> {friend_id}")
    
    # TODO: 실제 비즈니스 로직 구현
    # 1. 데이터베이스에 친구 요청 저장
    # 2. 알림 서비스로 푸시 알림 발송
    # 3. 실시간 알림을 위한 WebSocket 메시지 발송
    pass


async def handle_friend_accept(message: Dict[str, Any]):
    """
    친구 수락 이벤트 핸들러
    
    Args:
        message: 친구 수락 메시지
    """
    user_id = message.get("user_id")
    friend_id = message.get("friend_id")
    request_id = message.get("request_id")
    
    logger.info(f"친구 수락 수신: {user_id} -> {friend_id} (요청 ID: {request_id})")
    
    # TODO: 실제 비즈니스 로직 구현
    # 1. 친구 관계 테이블에 양방향 관계 추가
    # 2. 요청 상태 업데이트
    # 3. 알림 발송
    pass


async def handle_friend_reject(message: Dict[str, Any]):
    """
    친구 거절 이벤트 핸들러
    
    Args:
        message: 친구 거절 메시지
    """
    user_id = message.get("user_id")
    friend_id = message.get("friend_id")
    request_id = message.get("request_id")
    
    logger.info(f"친구 거절 수신: {user_id} -> {friend_id} (요청 ID: {request_id})")
    
    # TODO: 실제 비즈니스 로직 구현
    # 1. 요청 상태를 '거절됨'으로 업데이트
    # 2. 필요시 알림 발송
    pass


# 싱글톤 인스턴스 및 기본 핸들러 등록
friend_consumer = FriendRequestConsumer()
friend_consumer.register_handler("friend_request", handle_friend_request)
friend_consumer.register_handler("friend_accept", handle_friend_accept)
friend_consumer.register_handler("friend_reject", handle_friend_reject)

