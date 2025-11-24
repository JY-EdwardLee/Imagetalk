"""
Kafka 메시지 전송 서비스
=======================

Kafka로 메시지를 전송하는 서비스입니다.
"""

from kafka import KafkaProducer
from fastapi import HTTPException
from schemas.chat_schemas import Message
from schemas.user_schemas import KafkaUserEvent
from core.kafka_config import (
    KAFKA_BROKER_URL,
    KAFKA_TOPIC_CHAT,
    KAFKA_TOPIC_USER_EVENTS,
    KAFKA_TOPIC_CANVAS,
    KAFKA_PRODUCER_CLIENT_ID,
    KAFKA_PRODUCER_RETRIES,
    KAFKA_PRODUCER_BATCH_SIZE,
    KAFKA_PRODUCER_LINGER_MS,
    KAFKA_PRODUCER_BUFFER_MEMORY,
    KAFKA_PRODUCER_RETRY_BACKOFF_MS,
    KAFKA_PRODUCER_REQUEST_TIMEOUT_MS,
    KAFKA_PRODUCER_MAX_BLOCK_MS
)
import json
import logging
from typing import Optional, Dict, Any

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class KafkaService:
    """
    채팅 서비스용 Kafka Producer 클래스
    
    이 클래스는 채팅 서비스에서 발생하는 모든 이벤트를 Kafka로 전송합니다.
    
    주요 기능:
    - 채팅 메시지 전송
    - 사용자 이벤트 전송 (입장/퇴장)
    - 연결 상태 관리
    """
    
    def __init__(self):
        """
        Kafka Producer 초기화
        
        Kafka Producer를 생성하고 연결을 설정합니다.
        """
        try:
            self.producer = KafkaProducer(
                bootstrap_servers=KAFKA_BROKER_URL,
                client_id=KAFKA_PRODUCER_CLIENT_ID,
                value_serializer=lambda v: json.dumps(v, ensure_ascii=False).encode('utf-8'),
                key_serializer=lambda k: k.encode('utf-8') if k else None,
                retries=KAFKA_PRODUCER_RETRIES,
                batch_size=KAFKA_PRODUCER_BATCH_SIZE,
                linger_ms=KAFKA_PRODUCER_LINGER_MS,
                buffer_memory=KAFKA_PRODUCER_BUFFER_MEMORY,
                retry_backoff_ms=KAFKA_PRODUCER_RETRY_BACKOFF_MS,
                request_timeout_ms=KAFKA_PRODUCER_REQUEST_TIMEOUT_MS,
                max_block_ms=KAFKA_PRODUCER_MAX_BLOCK_MS
            )
            
            logger.info(f"✅ Kafka Producer 연결 성공: {KAFKA_BROKER_URL}")
            
        except Exception as e:
            logger.error(f"❌ Kafka Producer 연결 실패: {e}")
            raise HTTPException(status_code=500, detail=f"Kafka Producer 연결 실패: {str(e)}")
    
    def send_chat_message(self, user_id: str, room_id: str, content: str, metadata: Optional[Dict[str, Any]] = None) -> bool:
        """
        채팅 메시지를 Kafka로 전송
        
        Args:
            user_id: 사용자 ID
            room_id: 채팅방 ID
            content: 메시지 내용
            metadata: 추가 메타데이터
            
        Returns:
            bool: 전송 성공 여부
            
        Raises:
            HTTPException: 전송 실패 시
        """
        import uuid
        kafka_internal_id = str(uuid.uuid4())[:8]
        logger.info(f"📨 [KafkaService.send_chat_message 시작] internal_id={kafka_internal_id}, user_id={user_id}, room_id={room_id}, content={content[:30]}...")
        
        try:
            # 메시지 데이터 구성
            # message_id는 metadata에 포함되어 전달됨 (Redis에서 생성된 ID)
            message_data = {
                "user_id": user_id,
                "room_id": room_id,
                "content": content,
                "timestamp": self._get_current_timestamp(),
                "metadata": metadata or {}
            }
            
            logger.info(f"📨 [internal_id={kafka_internal_id}] producer.send 호출 전")
            logger.info(f"📨 [internal_id={kafka_internal_id}] ⭐ 전송할 메시지 전체 구조: {json.dumps(message_data, ensure_ascii=False, indent=2)}")
            logger.info(f"📨 [internal_id={kafka_internal_id}] ⭐ metadata 상세: {json.dumps(metadata or {}, ensure_ascii=False, indent=2)}")
            logger.info(f"📨 [internal_id={kafka_internal_id}] ⭐ metadata.isSchedule: {metadata.get('isSchedule') if metadata else 'NO_METADATA'}, type={type(metadata.get('isSchedule')) if metadata else 'NO_METADATA'}")
            # Kafka로 메시지 전송
            future = self.producer.send(
                KAFKA_TOPIC_CHAT,
                key=room_id,  # 파티션 키로 room_id 사용
                value=message_data
            )
            logger.info(f"📨 [internal_id={kafka_internal_id}] producer.send 호출 완료, future.get 대기 중...")
            
            # 전송 완료 대기
            record_metadata = future.get(timeout=10)
            
            logger.info(f"📨 [KafkaService.send_chat_message 성공] internal_id={kafka_internal_id}, topic={KAFKA_TOPIC_CHAT}, user_id={user_id}, room_id={room_id}, partition={record_metadata.partition}, offset={record_metadata.offset}")
            logger.info(f"📨 [internal_id={kafka_internal_id}] 메시지 내용: {message_data}")
            return True
            
        except Exception as e:
            logger.error(f"❌ [KafkaService.send_chat_message 실패] internal_id={kafka_internal_id}, error={e}")
            import traceback
            logger.error(traceback.format_exc())
            raise HTTPException(status_code=500, detail=f"채팅 메시지 전송 실패: {str(e)}")
    
    def send_user_event(self, event_type: str, user_id: str, room_id: str, message: str) -> bool:
        """
        사용자 이벤트를 Kafka로 전송
        
        Args:
            event_type: 이벤트 타입
                - user_joined: "??님이 입장했습니다"
                - user_left: "??님이 나갔습니다"
                - user_invited: "??님이 초대되었습니다"
                - user_kicked: "??님이 강퇴되었습니다"
            user_id: 사용자 ID
            room_id: 채팅방 ID
            message: 이벤트 메시지
            
        Returns:
            bool: 전송 성공 여부
            
        Raises:
            HTTPException: 전송 실패 시
        """
        try:
            # 이벤트 데이터 구성
            event_data = {
                "event_type": event_type,
                "user_id": user_id,
                "room_id": room_id,
                "message": message,
                "timestamp": self._get_current_timestamp()
            }
            
            # Kafka로 이벤트 전송
            future = self.producer.send(
                KAFKA_TOPIC_USER_EVENTS,
                key=room_id,  # 파티션 키로 room_id 사용
                value=event_data
            )
            
            # 전송 완료 대기
            record_metadata = future.get(timeout=10)
            
            # logger.info(f"👤 사용자 이벤트 전송 성공: {event_type} - {user_id} (파티션: {record_metadata.partition})")
            return True
            
        except Exception as e:
            # logger.error(f"❌ 사용자 이벤트 전송 실패: {e}")
            raise HTTPException(status_code=500, detail=f"사용자 이벤트 전송 실패: {str(e)}")
    
    def flush(self):
        """
        모든 대기 중인 메시지를 즉시 전송
        
        이 메서드는 Producer가 보유한 모든 메시지를 즉시 Kafka로 전송합니다.
        """
        try:
            self.producer.flush()
            # logger.info("✅ 모든 메시지 전송 완료")
        except Exception as e:
            # logger.error(f"❌ 메시지 플러시 실패: {e}")
            raise HTTPException(status_code=500, detail=f"메시지 플러시 실패: {str(e)}")
    
    def close(self):
        """
        Kafka Producer 연결 종료
        
        리소스를 정리하고 연결을 안전하게 종료합니다.
        """
        try:
            self.producer.close()
            # logger.info("✅ Kafka Producer 연결 종료")
        except Exception as e:
            # logger.error(f"❌ Kafka Producer 종료 실패: {e}")
            pass
    
    def send_canvas_event(self, event_type: str, canvas_id: str, data: Dict[str, Any]) -> bool:
        """
        캔버스 이벤트를 Kafka로 전송
        
        Args:
            event_type: 이벤트 타입 (object_created, object_updated, object_deleted, layer_toggled)
            canvas_id: 캔버스 ID
            data: 이벤트 데이터
            
        Returns:
            bool: 전송 성공 여부
        """
        try:
            message_data = {
                "event_type": event_type,
                "canvas_id": canvas_id,
                "data": data,
                "timestamp": self._get_current_timestamp()
            }
            
            logger.info(f"📤 Kafka 전송 시도: topic={KAFKA_TOPIC_CANVAS}, event_type={event_type}, canvas_id={canvas_id}")
            logger.debug(f"📤 전송할 메시지: {message_data}")
            
            # chat-producer와 chat-consumer가 1대1 관계이므로 key를 사용하지 않음
            # key를 사용하지 않으면 Kafka가 라운드로빈 방식으로 파티션을 선택하거나
            # Consumer가 모든 파티션을 할당받을 수 있음
            future = self.producer.send(
                KAFKA_TOPIC_CANVAS,
                key=None,  # key를 None으로 설정하여 파티션 자동 선택
                value=message_data
            )
            
            record_metadata = future.get(timeout=10)
            logger.info(f"✅ Kafka 전송 성공: event_type={event_type}, canvas_id={canvas_id}, topic={record_metadata.topic}, 파티션={record_metadata.partition}, offset={record_metadata.offset}")
            logger.debug(f"📨 전송된 메시지 내용: {message_data}")
            return True
            
        except Exception as e:
            logger.error(f"❌ 캔버스 이벤트 전송 실패: {e}")
            raise HTTPException(status_code=500, detail=f"캔버스 이벤트 전송 실패: {str(e)}")
    
    def _get_current_timestamp(self) -> str:
        """
        현재 시간을 ISO 형식으로 반환
        
        Returns:
            str: ISO 형식의 현재 시간
        """
        from datetime import datetime
        return datetime.now().isoformat()

# 전역 Producer 인스턴스
_kafka_service = None

def get_kafka_service():
    """
    Kafka Service 싱글톤 인스턴스 반환
    
    Returns:
        KafkaService: 서비스 인스턴스
    """
    global _kafka_service
    if _kafka_service is None:
        _kafka_service = KafkaService()
    return _kafka_service

def close_kafka_service():
    """
    Kafka Service 연결 종료
    """
    global _kafka_service
    if _kafka_service:
        _kafka_service.close()
        _kafka_service = None
