"""
Canvas Reply Consumer
=====================

chat-consumer가 MySQL 저장 후 실제 canvas_layer_object_id를 전송하는 reply topic을 소비합니다.
Redis의 temp_id를 실제 ID로 업데이트하고 프론트엔드에 전송합니다.
"""

from kafka import KafkaConsumer
from core.kafka_config import KAFKA_BROKER_URL
import os
import json
import asyncio
import logging
from typing import Dict, Any
from redis_service import get_redis_service
from services.socketio_service import sio

logger = logging.getLogger(__name__)

# Reply topic 설정
KAFKA_TOPIC_CANVAS_REPLY = os.getenv('KAFKA_TOPIC_CANVAS_REPLY', 'canvas-events-reply')

class CanvasReplyConsumer:
    """Canvas Reply Topic Consumer"""
    
    def __init__(self):
        self.consumer = None
        self.running = False
    
    def start(self):
        """Consumer 시작"""
        try:
            self.consumer = KafkaConsumer(
                KAFKA_TOPIC_CANVAS_REPLY,
                bootstrap_servers=KAFKA_BROKER_URL,
                group_id='chat_producer_canvas_reply_consumer',
                client_id='chat_producer_canvas_reply',
                auto_offset_reset='latest',
                enable_auto_commit=True,
                value_deserializer=lambda m: json.loads(m.decode('utf-8')) if m else None
            )
            
            self.running = True
            logger.info(f"✅ Canvas Reply Consumer 시작: topic={KAFKA_TOPIC_CANVAS_REPLY}")
            
            # 비동기로 메시지 소비
            asyncio.create_task(self._consume_messages())
            
        except Exception as e:
            logger.error(f"❌ Canvas Reply Consumer 시작 실패: {e}")
    
    async def _consume_messages(self):
        """메시지 소비 (비동기)"""
        try:
            while self.running:
                # 메시지 폴링 (논블로킹)
                message_pack = self.consumer.poll(timeout_ms=1000)
                
                if message_pack:
                    for topic_partition, messages in message_pack.items():
                        for message in messages:
                            await self._handle_reply_message(message.value)
                
                # 짧은 대기
                await asyncio.sleep(0.1)
                
        except Exception as e:
            logger.error(f"❌ Canvas Reply Consumer 메시지 소비 실패: {e}")
            import traceback
            logger.error(traceback.format_exc())
    
    async def _handle_reply_message(self, data: Dict[str, Any]):
        """Reply 메시지 처리"""
        try:
            event_type = data.get("event_type")
            
            if event_type == "canvas_object_id_created":
                canvas_id = data.get("canvas_id")
                layer_id = data.get("layer_id")
                temp_id = data.get("temp_id")
                actual_id = data.get("actual_id")  # 실제 canvas_layer_object_id
                user_id = data.get("user_id")
                
                logger.info(f"📨 Canvas Reply 수신: temp_id={temp_id} → actual_id={actual_id}, canvas_id={canvas_id}, layer_id={layer_id}")
                
                # 1. Redis 업데이트: temp_id → actual_id
                redis_service = get_redis_service()
                if redis_service:
                    updated = await redis_service.update_canvas_object_id(
                        canvas_id=int(canvas_id),
                        layer_id=int(layer_id),
                        temp_id=temp_id,
                        actual_id=int(actual_id)
                    )
                    
                    if updated:
                        logger.info(f"✅ Redis 업데이트 완료: temp_id={temp_id} → actual_id={actual_id}")
                    else:
                        logger.warning(f"⚠️ Redis 업데이트 실패: temp_id={temp_id}를 찾을 수 없음")
                else:
                    logger.warning(f"⚠️ Redis 서비스가 없습니다.")
                
                # 2. Socket.IO로 프론트엔드에 실제 ID 전송
                # 프로젝트 ID를 찾아서 room으로 사용
                try:
                    from db.database import AsyncSessionLocal
                    from models.canvas import CanvasRoom
                    from sqlalchemy import select
                    
                    async with AsyncSessionLocal() as db:
                        canvas_query = select(CanvasRoom).where(CanvasRoom.canvas_id == int(canvas_id))
                        canvas_result = await db.execute(canvas_query)
                        canvas_room = canvas_result.scalar_one_or_none()
                        
                        if canvas_room and canvas_room.project_id:
                            # 프로젝트 ID를 room으로 사용
                            project_id = str(canvas_room.project_id)
                            await sio.emit('canvas_object_id_updated', {
                                'canvas_id': int(canvas_id),
                                'layer_id': int(layer_id),
                                'temp_id': temp_id,
                                'canvas_layer_object_id': int(actual_id),  # 실제 ID
                                'user_id': int(user_id),
                                'timestamp': data.get('timestamp')
                            }, room=project_id)
                            logger.info(f"✅ 프론트엔드에 실제 ID 전송: temp_id={temp_id} → actual_id={actual_id}, room={project_id}")
                        else:
                            logger.warning(f"⚠️ canvas_id={canvas_id}에 해당하는 프로젝트를 찾을 수 없음")
                except Exception as emit_error:
                    logger.error(f"❌ Socket.IO 전송 실패: {emit_error}")
                    import traceback
                    logger.error(traceback.format_exc())
                    # 전송 실패해도 Redis 업데이트는 완료되었으므로 계속 진행
                
            else:
                logger.warning(f"⚠️ 알 수 없는 Reply 이벤트 타입: {event_type}")
                
        except Exception as e:
            logger.error(f"❌ Canvas Reply 처리 실패: {e}")
            import traceback
            logger.error(traceback.format_exc())
    
    def stop(self):
        """Consumer 중지"""
        self.running = False
        if self.consumer:
            self.consumer.close()
            logger.info("✅ Canvas Reply Consumer 중지")

# 전역 Consumer 인스턴스
_canvas_reply_consumer = None

def get_canvas_reply_consumer():
    """Canvas Reply Consumer 싱글톤 인스턴스 반환"""
    global _canvas_reply_consumer
    if _canvas_reply_consumer is None:
        _canvas_reply_consumer = CanvasReplyConsumer()
    return _canvas_reply_consumer

