"""
Kafka Consumer ?�비??
====================

Kafka?�서 메시지�??�신?�는 ?�비?�입?�다.
"""

from kafka import KafkaConsumer
from fastapi import HTTPException
from core.kafka_config import (
    KAFKA_BROKER_URL,
    KAFKA_TOPIC_CHAT,
    KAFKA_TOPIC_USER_EVENTS,
    KAFKA_CONSUMER_GROUP_ID,
    KAFKA_CONSUMER_CLIENT_ID,
    KAFKA_CONSUMER_AUTO_OFFSET_RESET,
    KAFKA_CONSUMER_ENABLE_AUTO_COMMIT,
    KAFKA_CONSUMER_SESSION_TIMEOUT_MS,
    KAFKA_CONSUMER_HEARTBEAT_INTERVAL_MS
)
import sys
from pathlib import Path

# BackEnd 디렉토리를 Python path에 추가
project_root = Path(__file__).parent.parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from chat.db.database import AsyncSessionLocal
from chat.models.message import Message as MessageModel, MessageType
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
import json
import asyncio
import logging
from typing import Dict, Any, Optional
from datetime import datetime

# 로깅 ?�정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class KafkaConsumerService:
    """
    채팅 ?�비?�용 Kafka Consumer ?�래??
    
    ???�래?�는 채팅 ?�비?�에??발생?�는 모든 ?�벤?��? Kafka로�????�신?�니??
    
    주요 기능:
    - 채팅 메시지 ?�신 �?처리
    - ?�용???�벤???�신 �?처리 (?�장/?�장)
    - ?�스???�벤???�신 �?처리 (?�림, 공�?)
    - ?�결 ?�태 관�?
    """
    
    def __init__(self):
        """
        Kafka Consumer 초기??
        
        Kafka Consumer�??�성?�고 ?�결???�정?�니??
        """
        self.consumer = None
        self.running = False
        self.stats = {
            "total_processed": 0,
            "chat_messages": 0,
            "user_events": 0,
            "system_events": 0,
            "errors": 0,
            "last_processed": None
        }
    
    def _json_deserializer(self, message):
        """
        JSON 메시지 ??��?�화
        
        Args:
            message: ?�신??메시지
            
        Returns:
            dict: ??��?�화??메시지 ?�이??
        """
        if message is None:
            return None
        try:
            return json.loads(message.decode('utf-8'))
        except Exception as e:
            # logger.error(f"??JSON ??��?�화 ?�패: {e}")
            return None
    
    async def start_consumer(self):
        """
        Kafka Consumer ?�작
        
        Consumer�??�작?�고 메시지 처리�??�작?�니??
        """
        try:
            # Kafka Consumer ?�성
            self.consumer = KafkaConsumer(
                KAFKA_TOPIC_CHAT,
                KAFKA_TOPIC_USER_EVENTS,
                bootstrap_servers=KAFKA_BROKER_URL,
                group_id=KAFKA_CONSUMER_GROUP_ID,
                client_id=KAFKA_CONSUMER_CLIENT_ID,
                auto_offset_reset=KAFKA_CONSUMER_AUTO_OFFSET_RESET,
                enable_auto_commit=KAFKA_CONSUMER_ENABLE_AUTO_COMMIT,
                value_deserializer=self._json_deserializer,
                session_timeout_ms=KAFKA_CONSUMER_SESSION_TIMEOUT_MS,
                heartbeat_interval_ms=KAFKA_CONSUMER_HEARTBEAT_INTERVAL_MS
            )
            
            self.running = True
            # logger.info(f"??Kafka Consumer ?�작 ?�공: {KAFKA_BROKER_URL}")
            # logger.info(f"?�� 구독 ?�픽: {KAFKA_TOPIC_CHAT}, {KAFKA_TOPIC_USER_EVENTS}, {KAFKA_TOPIC_SYSTEM_EVENTS}")
            
            # 메시지 처리 루프 ?�작
            await self._process_messages()
            
        except Exception as e:
            # logger.error(f"??Kafka Consumer ?�작 ?�패: {e}")
            self.running = False
            raise HTTPException(status_code=500, detail=f"Kafka Consumer ?�작 ?�패: {str(e)}")
    
    async def _process_messages(self):
        """
        메시지 처리 루프
        
        Kafka로�???메시지�??�신?�고 처리?�니??
        """
        try:
            while self.running:
                try:
                    # 메시지 ?�링 (5�??�?�아??
                    message_batch = self.consumer.poll(timeout_ms=5000)
                    
                    if message_batch:
                        for topic_partition, messages in message_batch.items():
                            for message in messages:
                                await self._handle_message(topic_partition.topic, message)
                    
                    # 짧�? ?��?(CPU ?�용??조절)
                    await asyncio.sleep(0.1)
                    
                except Exception as e:
                    # logger.error(f"??메시지 ?�링 �??�류: {e}")
                    self.stats["errors"] += 1
                    await asyncio.sleep(1)  # ?�류 ??1�??��?
                    
        except Exception as e:
            # logger.error(f"??메시지 처리 루프 ?�류: {e}")
            self.stats["errors"] += 1
        finally:
            # logger.info("?�� 메시지 처리 루프 종료")
            pass
    
    async def _handle_message(self, topic: str, message):
        """
        개별 메시지 처리
        
        Args:
            topic: ?�픽 ?�름
            message: 메시지 객체
        """
        try:
            data = message.value
            
            if not data:
                return
            
            timestamp = datetime.now()
            
            # logger.info(f"?�� 메시지 ?�신: {topic} - {data}")
            
            # ?�픽�?메시지 처리
            if topic == KAFKA_TOPIC_CHAT:
                await self._handle_chat_message(data)
                self.stats["chat_messages"] += 1
            elif topic == KAFKA_TOPIC_USER_EVENTS:
                await self._handle_user_event(data)
                self.stats["user_events"] += 1
            elif topic == KAFKA_TOPIC_SYSTEM_EVENTS:
                await self._handle_system_event(data)
                self.stats["system_events"] += 1
            
            # ?�계 ?�데?�트
            self.stats["total_processed"] += 1
            self.stats["last_processed"] = timestamp.isoformat()
            
            # logger.info(f"??메시지 처리 ?�료: {topic}")
            
        except Exception as e:
            # logger.error(f"??메시지 처리 ?�패: {e}")
            self.stats["errors"] += 1
    
    async def _handle_chat_message(self, data: Dict[str, Any]):
        """
        채팅 메시지 처리
        
        Args:
            data: 메시지 ?�이??
        """
        try:
            logger.info(f"?�� 채팅 메시지 처리: {data}")
            
            # MySQL??메시지 ?�??
            await self._save_message_to_mysql(data)
            
            # TODO: Redis 캐시 ?�데?�트
            # await self._update_redis_cache(data)
            
            # TODO: ?�시�??�림 ?�송
            # await self._send_realtime_notification(data)
            
            # TODO: 메시지 분석 (?�팸 ?�터�? ?�워??추출 ??
            # await self._analyze_message(data)
            
            self.stats["messages_processed"] += 1
            
        except Exception as e:
            logger.error(f"??채팅 메시지 처리 ?�패: {e}")
            self.stats["errors"] += 1
    
    async def _save_message_to_mysql(self, data: Dict[str, Any]):
        """
        채팅 메시지�?MySQL???�??
        
        Args:
            data: 메시지 ?�이??
        """
        try:
            user_id = data.get("user_id")
            project_id = data.get("room_id") or data.get("project_id")
            content = data.get("content")
            
            if not all([user_id, project_id, content]):
                logger.warning(f"?�️ ?�수 ?�이?��? ?�락?�었?�니?? {data}")
                return
            
            # DB ?�션 ?�성
            async with AsyncSessionLocal() as session:
                try:
                    # Message 모델 ?�성
                    message = MessageModel(
                        project_id=int(project_id),
                        sender_id=int(user_id),
                        content=content,
                        message_type=MessageType.TEXT
                    )
                    
                    # DB???�??
                    session.add(message)
                    await session.commit()
                    
                    logger.info(f"??메시지 ?�???�료: project_id={project_id}, sender_id={user_id}")
                    
                except Exception as e:
                    await session.rollback()
                    logger.error(f"??DB ?�???�패: {e}")
                    raise
                    
        except Exception as e:
            logger.error(f"??MySQL 메시지 ?�???�패: {e}")
    
    async def _handle_user_event(self, data: Dict[str, Any]):
        """
        ?�용???�벤??처리 (?�장/?�장 ??
        
        Args:
            data: ?�벤???�이??
        """
        try:
            event_type = data.get("event_type", "unknown")
            user_id = data.get("user_id", "unknown")
            project_id = data.get("room_id", "unknown")  # room_id??project_id?� ?�일
            
            # logger.info(f"?�� ?�용???�벤??처리: {event_type} - {user_id} ({project_id})")
            
            if event_type == "user_joined":
                await self._process_user_joined(data)
            elif event_type == "user_left":
                await self._process_user_left(data)
            
            # TODO: ?�용???�동 로그 ?�??
            # await self._log_user_activity(data)
            
        except Exception as e:
            # logger.error(f"???�용???�벤??처리 ?�패: {e}")
            self.stats["errors"] += 1
    
    async def _handle_system_event(self, data: Dict[str, Any]):
        """
        ?�스???�벤??처리 (?�림, 공�??�항 ??
        
        Args:
            data: ?�스???�벤???�이??
        """
        try:
            event_type = data.get("event_type", "unknown")
            message = data.get("message", "")
            project_id = data.get("room_id")
            
            # logger.info(f"?�� ?�스???�벤??처리: {event_type} - {message}")
            
            # TODO: ?�스???�림 처리
            # await self._process_system_notification(data)
            
            # TODO: 관리자 ?�림
            # await self._notify_administrators(data)
            
        except Exception as e:
            # logger.error(f"???�스???�벤??처리 ?�패: {e}")
            self.stats["errors"] += 1
    
    async def _process_user_joined(self, data: Dict[str, Any]):
        """?�용???�장 처리"""
        try:
            user_id = data.get("user_id")
            project_id = data.get("room_id")
            
            # logger.info(f"?�� ?�용???�장: {user_id} ??{project_id}")
            
            # TODO: ?�용???�라???�태 ?�데?�트
            # await self._update_user_online_status(user_id, True)
            
            # TODO: ?�로?�트(채팅�? ?�용?????�데?�트
            # await self._update_project_user_count(project_id)
            
        except Exception as e:
            # logger.error(f"???�용???�장 처리 ?�패: {e}")
            pass
    
    async def _process_user_left(self, data: Dict[str, Any]):
        """?�용???�장 처리"""
        try:
            user_id = data.get("user_id")
            project_id = data.get("room_id")
            
            # logger.info(f"?�� ?�용???�장: {user_id} ??{project_id}")
            
            # TODO: ?�용???�프?�인 ?�태 ?�데?�트
            # await self._update_user_online_status(user_id, False)
            
            # TODO: ?�로?�트(채팅�? ?�용?????�데?�트
            # await self._update_project_user_count(project_id)
            
        except Exception as e:
            # logger.error(f"???�용???�장 처리 ?�패: {e}")
            pass
    
    async def stop_consumer(self):
        """
        Kafka Consumer 중�?
        
        Consumer�??�전?�게 중�??�니??
        """
        try:
            self.running = False
            
            if self.consumer:
                self.consumer.close()
                # logger.info("??Kafka Consumer ?�결 종료")
            
            # logger.info("?�� Kafka Consumer가 중�??�었?�니??")
            
        except Exception as e:
            # logger.error(f"??Kafka Consumer 종료 ?�패: {e}")
            pass
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Consumer ?�계 반환
        
        Returns:
            Dict[str, Any]: Consumer ?�계 ?�보
        """
        return {
            "status": "running" if self.running else "stopped",
            "stats": self.stats,
            "kafka_broker": KAFKA_BROKER_URL,
            "topics": [KAFKA_TOPIC_CHAT, KAFKA_TOPIC_USER_EVENTS, KAFKA_TOPIC_SYSTEM_EVENTS]
        }

# ?�역 Consumer ?�스?�스
_kafka_consumer = None

def get_chat_consumer():
    """
    Kafka Consumer Service ?��????�스?�스 반환
    
    Returns:
        KafkaConsumerService: Consumer Service ?�스?�스
    """
    global _kafka_consumer
    if _kafka_consumer is None:
        _kafka_consumer = KafkaConsumerService()
    return _kafka_consumer

async def stop_chat_consumer():
    """
    Kafka Consumer Service ?�결 종료
    """
    global _kafka_consumer
    if _kafka_consumer:
        await _kafka_consumer.stop_consumer()
        _kafka_consumer = None
