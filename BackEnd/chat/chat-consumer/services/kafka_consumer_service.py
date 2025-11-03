"""
Kafka Consumer 서비스
====================

Kafka에서 메시지를 수신하는 서비스입니다.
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

from db.database import AsyncSessionLocal
from models.message import Message as MessageModel
from models.canvas import MediaFile, CanvasRoom
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
import json
import asyncio
import logging
from typing import Dict, Any, Optional
import base64
import httpx
from core.config import settings
import os
from datetime import datetime

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class KafkaConsumerService:
    """
    채팅 서비스용 Kafka Consumer 클래스
    
    이 클래스는 채팅 서비스에서 발생하는 모든 이벤트를 Kafka로부터 수신합니다.
    
    주요 기능:
    - 채팅 메시지 수신 및 처리
    - 사용자 이벤트 수신 및 처리 (입장/퇴장)
    - 시스템 이벤트 수신 및 처리 (알림, 공지 등)
    - 연결 상태 관리
    """
    
    def __init__(self):
        """
        Kafka Consumer 초기화
        
        Kafka Consumer를 생성하고 연결을 설정합니다.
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
        JSON 메시지 역직렬화
        
        Args:
            message: 수신된 메시지
            
        Returns:
            dict: 역직렬화된 메시지 데이터
        """
        if message is None:
            return None
        try:
            return json.loads(message.decode('utf-8'))
        except Exception as e:
            logger.error(f"❌ JSON 역직렬화 실패: {e}")
            return None
    
    async def start_consumer(self):
        """
        Kafka Consumer 시작
        
        Consumer를 시작하고 메시지 처리를 시작합니다.
        """
        try:
            # Kafka Consumer 생성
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
            logger.info(f"✅ Kafka Consumer 시작 성공: {KAFKA_BROKER_URL}")
            logger.info(f"📡 구독 토픽: {KAFKA_TOPIC_CHAT}, {KAFKA_TOPIC_USER_EVENTS}")
            
            # 메시지 처리 루프 시작
            await self._process_messages()
            
        except Exception as e:
            logger.error(f"❌ Kafka Consumer 시작 실패: {e}")
            self.running = False
            raise HTTPException(status_code=500, detail=f"Kafka Consumer 시작 실패: {str(e)}")
    
    async def _process_messages(self):
        """
        메시지 처리 루프
        
        Kafka로부터 메시지를 수신하고 처리합니다.
        """
        try:
            while self.running:
                try:
                    # 메시지 폴링 (5초 타임아웃)
                    message_batch = self.consumer.poll(timeout_ms=5000)
                    
                    if message_batch:
                        for topic_partition, messages in message_batch.items():
                            for message in messages:
                                await self._handle_message(topic_partition.topic, message)
                    
                    # 짧은 대기 (CPU 사용률 조절)
                    await asyncio.sleep(0.1)
                    
                except Exception as e:
                    logger.error(f"❌ 메시지 폴링 중 오류: {e}")
                    self.stats["errors"] += 1
                    await asyncio.sleep(1)  # 오류 후 1초 대기
                    
        except Exception as e:
            logger.error(f"❌ 메시지 처리 루프 오류: {e}")
            self.stats["errors"] += 1
        finally:
            logger.info("🛑 메시지 처리 루프 종료")
    
    async def _handle_message(self, topic: str, message):
        """
        개별 메시지 처리
        
        Args:
            topic: 토픽 이름
            message: 메시지 객체
        """
        try:
            data = message.value
            
            if not data:
                return
            
            timestamp = datetime.now()
            
            logger.info(f"📨 메시지 수신: {topic} - {data}")
            
            # 토픽별 메시지 처리
            if topic == KAFKA_TOPIC_CHAT:
                await self._handle_chat_message(data)
                self.stats["chat_messages"] += 1
            elif topic == KAFKA_TOPIC_USER_EVENTS:
                await self._handle_user_event(data)
                self.stats["user_events"] += 1
            
            # 통계 업데이트
            self.stats["total_processed"] += 1
            self.stats["last_processed"] = timestamp.isoformat()
            
            logger.info(f"✅ 메시지 처리 완료: {topic}")
            
        except Exception as e:
            logger.error(f"❌ 메시지 처리 실패: {e}")
            self.stats["errors"] += 1
    
    async def _handle_chat_message(self, data: Dict[str, Any]):
        """
        채팅 메시지 처리
        
        Args:
            data: 메시지 데이터
        """
        try:
            logger.info(f"📨 채팅 메시지 처리: {data}")
            
            # MySQL에 메시지 저장
            message_id = await self._save_message_to_mysql(data)

            # 이미지면 media-producer 업로드 트리거
            metadata = (data or {}).get("metadata") or {}
            if (metadata.get("message_type") or "TEXT") == "IMAGE":
                await self._upload_to_media_producer(data, message_id)
            
            self.stats["chat_messages"] += 1
            
        except Exception as e:
            logger.error(f"❌ 채팅 메시지 처리 실패: {e}")
            self.stats["errors"] += 1
    
    async def _save_message_to_mysql(self, data: Dict[str, Any]):
        """
        채팅 메시지를 MySQL에 저장
        
        Args:
            data: 메시지 데이터
        """
        try:
            user_id = data.get("user_id")
            project_id = data.get("room_id") or data.get("project_id")
            content = data.get("content")
            metadata = (data or {}).get("metadata") or {}
            
            if not all([user_id, project_id, content]):
                logger.warning(f"⚠️ 필수 데이터가 누락되었습니다: {data}")
                return
            
            async with AsyncSessionLocal() as session:
                try:
                    # MessageModel 생성 (messages 테이블)
                    message = MessageModel(
                        project_id=int(project_id),
                        sender_id=int(user_id),
                        content=content,
                        message_type=(metadata.get("message_type") or "TEXT"),
                        canvas_id=None,  # 이미지인 경우 나중에 업데이트
                        is_deleted=False,
                        is_updated=False
                    )
                    
                    # DB에 저장
                    session.add(message)
                    await session.commit()
                    await session.refresh(message)
                    
                    logger.info(f"✅ 메시지 저장 완료: project_id={project_id}, sender_id={user_id}, message_id={message.message_id}")
                    return message.message_id
                except Exception as e:
                    await session.rollback()
                    logger.error(f"❌ DB 저장 실패: {e}")
                    raise
                    
        except Exception as e:
            logger.error(f"❌ MySQL 메시지 저장 실패: {e}")
    
    # 소비자에서의 Redis 캐시 업데이트 로직은 제거되었습니다 (프로듀서 전담)
    
    async def _upload_to_media_producer(self, data: Dict[str, Any], saved_message_id: Optional[int]):
        try:
            if not settings.MEDIA_BASE_URL:
                logger.warning("MEDIA_BASE_URL 미설정 - 업로드 스킵")
                return
            upload_url = settings.MEDIA_BASE_URL.rstrip('/') + "/api/media/producer/message/"

            project_id = int(data.get("room_id") or data.get("project_id"))
            uploader_id = int(data.get("user_id"))
            md = (data.get("metadata") or {})
            tag = md.get("tag") or ""
            file_name = md.get("file_name") or "image.png"
            content = data.get("content") or ""

            if content.startswith("data:") and "," in content:
                header, b64 = content.split(',', 1)
                mime = header.split(';')[0].replace('data:', '') or 'application/octet-stream'
                file_bytes = base64.b64decode(b64)
            else:
                mime = 'application/octet-stream'
                file_bytes = content.encode('utf-8')

            files = {"media_file": (file_name, file_bytes, mime)}
            form = {
                "project_id": str(project_id),
                "message_id": str(saved_message_id or 0),
                "uploader_id": str(uploader_id),
                "tag": tag
            }

            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.post(upload_url, data=form, files=files)
                resp.raise_for_status()
                logger.info(f"✅ media 업로드 호출 성공: message_id={saved_message_id}")
        except Exception as e:
            logger.error(f"❌ media 업로드 호출 실패: {e}")
    
    async def _handle_user_event(self, data: Dict[str, Any]):
        """
        사용자 이벤트 처리 (입장/퇴장 등)
        
        Args:
            data: 이벤트 데이터
        """
        try:
            event_type = data.get("event_type", "unknown")
            user_id = data.get("user_id", "unknown")
            project_id = data.get("room_id", "unknown")
            
            logger.info(f"📨 사용자 이벤트 처리: {event_type} - {user_id} ({project_id})")
            
            if event_type == "user_joined":
                await self._process_user_joined(data)
            elif event_type == "user_left":
                await self._process_user_left(data)
            
        except Exception as e:
            logger.error(f"❌ 사용자 이벤트 처리 실패: {e}")
            self.stats["errors"] += 1
    
    async def _process_user_joined(self, data: Dict[str, Any]):
        """사용자 입장 처리"""
        try:
            user_id = data.get("user_id")
            project_id = data.get("room_id")
            
            logger.info(f"📨 사용자 입장: {user_id} in {project_id}")
            
            # TODO: 사용자 온라인 상태 업데이트
            # await self._update_user_online_status(user_id, True)
            
        except Exception as e:
            logger.error(f"❌ 사용자 입장 처리 실패: {e}")
            pass
    
    async def _process_user_left(self, data: Dict[str, Any]):
        """사용자 퇴장 처리"""
        try:
            user_id = data.get("user_id")
            project_id = data.get("room_id")
            
            logger.info(f"📨 사용자 퇴장: {user_id} in {project_id}")
            
            # TODO: 사용자 오프라인 상태 업데이트
            # await self._update_user_online_status(user_id, False)
            
        except Exception as e:
            logger.error(f"❌ 사용자 퇴장 처리 실패: {e}")
            pass
    
    async def stop_consumer(self):
        """
        Kafka Consumer 중지
        
        Consumer를 안전하게 중지합니다.
        """
        try:
            self.running = False
            
            if self.consumer:
                self.consumer.close()
                logger.info("✅ Kafka Consumer 연결 종료")
            
            logger.info("🛑 Kafka Consumer가 중지되었습니다.")
            
        except Exception as e:
            logger.error(f"❌ Kafka Consumer 종료 실패: {e}")
            pass
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Consumer 통계 반환
        
        Returns:
            Dict[str, Any]: Consumer 통계 정보
        """
        return {
            "status": "running" if self.running else "stopped",
            "stats": self.stats,
            "kafka_broker": KAFKA_BROKER_URL,
            "topics": [KAFKA_TOPIC_CHAT, KAFKA_TOPIC_USER_EVENTS]
        }

# 전역 Consumer 인스턴스
_kafka_consumer = None

def get_chat_consumer():
    """
    Kafka Consumer Service 싱글톤 인스턴스 반환
    
    Returns:
        KafkaConsumerService: Consumer Service 인스턴스
    """
    global _kafka_consumer
    if _kafka_consumer is None:
        _kafka_consumer = KafkaConsumerService()
    return _kafka_consumer

async def stop_chat_consumer():
    """
    Kafka Consumer Service 연결 종료
    """
    global _kafka_consumer
    if _kafka_consumer:
        await _kafka_consumer.stop_consumer()
        _kafka_consumer = None
