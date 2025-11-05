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
    KAFKA_TOPIC_CANVAS,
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
# ⚠️ 이미지 메시지는 chat-producer에서 직접 처리하므로 더 이상 필요 없음
# from models.canvas import MediaFile, CanvasRoom, CanvasLayer
from models.project import ProjectMember
from models.user import User
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
import json
import asyncio
import logging
from typing import Dict, Any, Optional
import base64
import httpx
from kafka import KafkaProducer
from core.config import settings
from core.kafka_config import KAFKA_BROKER_URL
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
                KAFKA_TOPIC_CANVAS,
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
            logger.info(f"📡 구독 토픽: {KAFKA_TOPIC_CHAT}, {KAFKA_TOPIC_USER_EVENTS}, {KAFKA_TOPIC_CANVAS}")
            
            # Consumer가 파티션 할당을 받을 때까지 대기 (더 길게)
            import time
            logger.info("⏳ 파티션 할당 대기 중...")
            time.sleep(5)  # 5초 대기 (Kafka 그룹 조인 완료 대기)
            
            # 할당된 파티션 확인
            assigned_partitions = self.consumer.assignment()
            if assigned_partitions:
                logger.info(f"✅ 할당된 파티션: {assigned_partitions}")
                
                # 각 파티션의 현재 offset 확인
                for tp in assigned_partitions:
                    try:
                        # 파티션의 최신 offset 조회
                        end_offsets = self.consumer.end_offsets([tp])
                        current_position = self.consumer.position(tp)
                        logger.info(f"📊 {tp}: current_offset={current_position}, end_offset={end_offsets.get(tp, 'N/A')}")
                    except Exception as e:
                        logger.warning(f"⚠️ {tp} offset 조회 실패: {e}")
            else:
                logger.warning(f"⚠️ 할당된 파티션이 없습니다. Kafka 그룹 조인 상태를 확인하세요.")
            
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
            logger.info("🔄 메시지 처리 루프 시작")
            poll_count = 0
            while self.running:
                try:
                    # 메시지 폴링 (5초 타임아웃)
                    message_batch = self.consumer.poll(timeout_ms=5000)
                    poll_count += 1
                    
                    # 5번마다 상태 로그 출력 (25초마다)
                    if poll_count % 5 == 0:
                        # 할당된 파티션과 현재 offset 상태 확인
                        assigned = self.consumer.assignment()
                        if assigned:
                            offset_info = []
                            for tp in assigned:
                                try:
                                    pos = self.consumer.position(tp)
                                    end_offsets = self.consumer.end_offsets([tp])
                                    end_pos = end_offsets.get(tp, -1)
                                    offset_info.append(f"{tp.topic}[{tp.partition}]: pos={pos}, end={end_pos}")
                                except:
                                    offset_info.append(f"{tp.topic}[{tp.partition}]: N/A")
                            logger.info(f"🔄 폴링 중... (poll_count={poll_count}, message_batch={bool(message_batch)}, offsets={offset_info})")
                        else:
                            logger.info(f"🔄 폴링 중... (poll_count={poll_count}, message_batch={bool(message_batch)}, 파티션 미할당)")
                    
                    if message_batch:
                        logger.info(f"✅ 메시지 배치 수신: {len(message_batch)}개 파티션")
                        for topic_partition, messages in message_batch.items():
                            logger.info(f"📦 파티션 {topic_partition}에서 {len(messages)}개 메시지 수신")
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
                logger.warning(f"⚠️ 빈 메시지 수신: topic={topic}")
                return
            
            timestamp = datetime.now()
            
            logger.info(f"📨 메시지 수신: topic={topic}, partition={message.partition}, offset={message.offset}")
            logger.info(f"📨 메시지 내용: {data}")
            
            # ⚠️ 이미지 메시지 조기 필터링 (KAFKA_TOPIC_CHAT인 경우)
            if topic == KAFKA_TOPIC_CHAT:
                metadata = (data or {}).get("metadata") or {}
                message_type = metadata.get("message_type") or data.get("message_type") or "TEXT"
                
                if message_type == "IMAGE":
                    logger.warning(f"🚫 이미지 메시지 조기 차단 (Kafka 수신 레벨): topic={topic}, message_type={message_type}")
                    logger.warning(f"🚫 이 메시지는 _handle_chat_message로 전달되지 않습니다. chat-producer에서 이미 처리되었습니다.")
                    logger.warning(f"🚫 메시지 내용: {str(data)[:200]}...")
                    # 통계는 업데이트하지 않고 바로 리턴
                    return
            
            # 토픽별 메시지 처리
            if topic == KAFKA_TOPIC_CHAT:
                logger.info(f"✅ chat-messages 토픽으로 라우팅")
                await self._handle_chat_message(data)
                self.stats["chat_messages"] += 1
            elif topic == KAFKA_TOPIC_USER_EVENTS:
                logger.info(f"✅ user-events 토픽으로 라우팅")
                await self._handle_user_event(data)
                self.stats["user_events"] += 1
            elif topic == KAFKA_TOPIC_CANVAS:
                logger.info(f"✅ canvas-events 토픽으로 라우팅")
                await self._handle_canvas_event(data)
                self.stats["canvas_events"] = self.stats.get("canvas_events", 0) + 1
            else:
                logger.warning(f"⚠️ 알 수 없는 토픽: {topic}")
            
            # 통계 업데이트
            self.stats["total_processed"] += 1
            self.stats["last_processed"] = timestamp.isoformat()
            
            logger.info(f"✅ 메시지 처리 완료: {topic}")
            
        except Exception as e:
            logger.error(f"❌ 메시지 처리 실패: {e}")
            self.stats["errors"] += 1
    
    async def _handle_chat_message(self, data: Dict[str, Any]):
        """
        채팅 메시지 처리 (새로운 구조)
        
        플로우:
        1. Message 저장 (canvas_id는 None으로 시작)
        2. 이미지인 경우: MediaFile, CanvasRoom, CanvasLayer 생성
        3. Message의 canvas_id 업데이트
        4. Reply topic으로 완료 이벤트 발행
        
        Args:
            data: 메시지 데이터 (이미지인 경우 media_id, file_url 포함)
        """
        try:
            logger.info(f"📨 채팅 메시지 처리: {data}")
            
            metadata = (data or {}).get("metadata") or {}
            message_type = metadata.get("message_type") or data.get("message_type") or "TEXT"
            
            logger.info(f"🔍 메시지 타입 확인: message_type={message_type}, metadata={metadata}")
            
            # ⚠️ 이미지 메시지는 chat-producer의 handle_image_message에서 직접 처리되므로
            # chat-consumer에서는 완전히 무시하여 중복 저장 방지
            if message_type == "IMAGE":
                logger.warning(f"🚫 이미지 메시지 무시 (chat-producer에서 이미 처리됨): message_type={message_type}, content={data.get('content', '')[:50]}...")
                logger.warning(f"🚫 이 메시지는 저장되지 않습니다. 중복 저장을 방지하기 위해 완전히 무시합니다.")
                return  # Message도 저장하지 않고 완전히 무시
            
            # 텍스트 메시지만 처리
            # 1. MySQL에 메시지 저장
            message_id = await self._save_message_to_mysql(data)
            
            if not message_id:
                logger.warning("⚠️ 메시지 저장 실패 - 처리 중단")
                return
            
            # 2. Reply topic으로 완료 이벤트 발행
            await self._publish_chat_reply(
                project_id=data.get("room_id") or data.get("project_id"),
                user_id=data.get("user_id"),
                message_id=message_id,
                canvas_id=None,
                file_url=None
            )
            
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
    
    # ⚠️ 이미지 메시지는 chat-producer에서 직접 처리하므로
    # _handle_image_storage와 _update_message_canvas_id 함수는 더 이상 사용하지 않음
    # (코드는 유지하되 호출하지 않음)
    
    async def _publish_chat_reply(
        self,
        project_id: Any,
        user_id: Any,
        message_id: int,
        canvas_id: Optional[int],
        file_url: Optional[str]
    ):
        """
        chat-producer로 완료 이벤트 발행 (Reply topic)
        
        Args:
            project_id: 프로젝트 ID
            user_id: 사용자 ID
            message_id: 메시지 ID
            canvas_id: 캔버스 ID (이미지인 경우)
            file_url: 이미지 URL (이미지인 경우)
        """
        try:
            # Reply topic 설정
            reply_topic = os.getenv('KAFKA_TOPIC_CHAT_REPLY', 'chat-messages-reply')
            
            # Producer 생성 (임시)
            producer = KafkaProducer(
                bootstrap_servers=KAFKA_BROKER_URL,
                value_serializer=lambda v: json.dumps(v, ensure_ascii=False).encode('utf-8'),
                client_id='chat_consumer_reply_producer'
            )
            
            reply_data = {
                "project_id": str(project_id),
                "user_id": str(user_id),
                "message_id": message_id,
                "canvas_id": canvas_id,
                "file_url": file_url,
                "timestamp": datetime.now().isoformat()
            }
            
            future = producer.send(reply_topic, value=reply_data)
            future.get(timeout=10)
            producer.close()
            
            logger.info(f"✅ Reply 이벤트 발행 완료: message_id={message_id}, canvas_id={canvas_id}")
            
        except Exception as e:
            logger.error(f"❌ Reply 이벤트 발행 실패: {e}")
            # Reply 실패해도 메시지 저장은 완료되었으므로 계속 진행
    
    async def _handle_canvas_event(self, data: Dict[str, Any]):
        """
        캔버스 이벤트 처리 (MySQL 저장)
        
        플로우:
        1. Kafka에서 canvas_object_created 이벤트 수신
        2. CanvasLayerObject를 MySQL에 저장
        
        Args:
            data: 캔버스 이벤트 데이터 {
                "event_type": "canvas_object_created",
                "canvas_id": int,
                "layer_id": int,
                "user_id": int,
                "project_id": int,
                "data": {
                    "object_type": str,
                    "x": int,
                    "y": int,
                    "points": List[Dict],
                    "fill": str,
                    "stroke": str,
                    "radius": int,
                    "width": int,
                    "height": int,
                    "z_index": int
                },
                "timestamp": str
            }
        """
        try:
            logger.info(f"🎨 캔버스 이벤트 처리 시작: {data}")
            
            event_type = data.get("event_type")
            
            if event_type != "canvas_object_created":
                logger.warning(f"⚠️ 지원하지 않는 캔버스 이벤트 타입: {event_type}")
                return
            
            # Kafka 메시지 구조: {"event_type": "...", "canvas_id": "...", "data": {...}, "timestamp": "..."}
            canvas_id = data.get("canvas_id")
            object_data = data.get("data", {})  # 실제 객체 데이터
            
            # object_data에서 메타데이터와 객체 속성 추출
            layer_id = object_data.get("layer_id")
            user_id = object_data.get("user_id")
            
            # canvas_id는 문자열로 올 수 있으므로 정수 변환
            try:
                canvas_id = int(canvas_id) if canvas_id else None
            except (ValueError, TypeError):
                canvas_id = None
            
            if not all([canvas_id, layer_id, user_id]):
                logger.warning(f"⚠️ 필수 데이터가 누락되었습니다: canvas_id={canvas_id}, layer_id={layer_id}, user_id={user_id}")
                logger.warning(f"⚠️ 받은 데이터 구조: {data}")
                return
            
            # MySQL에 CanvasLayerObject 저장
            async with AsyncSessionLocal() as session:
                try:
                    from models.canvas import CanvasLayerObject
                    
                    canvas_object = CanvasLayerObject(
                        canvas_layer_id=int(layer_id),
                        object_type=object_data.get("object_type", "PEN"),
                        x=object_data.get("x"),
                        y=object_data.get("y"),
                        points=object_data.get("points"),  # JSON으로 자동 변환
                        fill=object_data.get("fill"),
                        stroke=object_data.get("stroke"),
                        radius=object_data.get("radius"),
                        width=object_data.get("width"),
                        height=object_data.get("height"),
                        z_index=object_data.get("z_index", 0)
                    )
                    
                    logger.info(f"📝 CanvasLayerObject 생성: layer_id={layer_id}, object_type={object_data.get('object_type')}, x={object_data.get('x')}, y={object_data.get('y')}")
                    
                    session.add(canvas_object)
                    await session.commit()
                    await session.refresh(canvas_object)
                    
                    logger.info(f"✅ 캔버스 객체 MySQL 저장 완료: canvas_id={canvas_id}, layer_id={layer_id}, object_id={canvas_object.canvas_layer_object_id}, user_id={user_id}")
                    logger.info(f"✅ 저장된 객체: object_type={object_data.get('object_type')}, x={object_data.get('x')}, y={object_data.get('y')}")
                    
                except Exception as e:
                    await session.rollback()
                    logger.error(f"❌ 캔버스 객체 MySQL 저장 실패: {e}")
                    import traceback
                    logger.error(traceback.format_exc())
                    raise
                    
        except Exception as e:
            logger.error(f"❌ 캔버스 이벤트 처리 실패: {e}")
            import traceback
            logger.error(traceback.format_exc())
            self.stats["errors"] += 1
    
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
            "topics": [KAFKA_TOPIC_CHAT, KAFKA_TOPIC_USER_EVENTS, KAFKA_TOPIC_CANVAS]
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
