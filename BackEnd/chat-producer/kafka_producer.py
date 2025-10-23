"""
채팅 서비스 Kafka Producer
=========================

이 파일은 채팅 서비스에서 Kafka로 메시지를 전송하는 Producer 로직을 담당합니다.

주요 기능:
1. Kafka Producer 연결 관리
2. 채팅 메시지 전송
3. 사용자 이벤트 전송
4. 시스템 이벤트 전송

사용 예시:
    from kafka_producer import ChatKafkaProducer
    
    producer = ChatKafkaProducer()
    producer.send_chat_message("user123", "room1", "안녕하세요!")
    producer.send_user_event("user_joined", "user123", "room1", "사용자가 입장했습니다.")
"""

from kafka import KafkaProducer
from fastapi import HTTPException
from .chat_schema import KafkaChatMessage, KafkaUserEvent
import json
import logging
from typing import Optional, Dict, Any

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 상수 정의
KAFKA_BROKER_URL = 'localhost:9092'           # Kafka 브로커 주소
KAFKA_TOPIC_CHAT = 'chat-messages'            # 채팅 메시지 토픽
KAFKA_TOPIC_USER_EVENTS = 'user-events'       # 사용자 이벤트 토픽
KAFKA_TOPIC_SYSTEM_EVENTS = 'system-events'   # 시스템 이벤트 토픽
PRODUCER_CLIENT_ID = 'chat_producer'          # Producer 클라이언트 ID

class ChatKafkaProducer:
    """
    채팅 서비스용 Kafka Producer 클래스
    
    이 클래스는 채팅 서비스에서 발생하는 모든 이벤트를 Kafka로 전송합니다.
    
    주요 기능:
    - 채팅 메시지 전송
    - 사용자 이벤트 전송 (입장/퇴장)
    - 시스템 이벤트 전송 (알림, 공지)
    - 연결 상태 관리
    """
    
    def __init__(self):
        """
        Kafka Producer 초기화
        
        Kafka 브로커에 연결하고 필요한 설정을 수행합니다.
        """
        try:
            # JSON 직렬화 함수
            def json_serializer(message):
                """메시지를 JSON으로 직렬화"""
                return json.dumps(message, ensure_ascii=False).encode('utf-8')
            
            # Kafka Producer 생성
            self.producer = KafkaProducer(
                bootstrap_servers=KAFKA_BROKER_URL,
                value_serializer=json_serializer,
                client_id=PRODUCER_CLIENT_ID,
                # 메시지 전송 보장 설정
                acks='all',                    # 모든 복제본이 메시지를 받을 때까지 대기
                retries=3,                     # 실패 시 3번 재시도
                retry_backoff_ms=100,         # 재시도 간격 100ms
                request_timeout_ms=30000,     # 요청 타임아웃 30초
                max_block_ms=10000           # 최대 블록 시간 10초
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
            metadata: 추가 메타데이터 (선택사항)
            
        Returns:
            bool: 전송 성공 여부
            
        Raises:
            HTTPException: 전송 실패 시
        """
        try:
            # 메시지 스키마 생성
            message = KafkaChatMessage(
                message_type="chat_message",
                user_id=user_id,
                room_id=room_id,
                content=content,
                timestamp=json.dumps({"timestamp": self._get_current_timestamp()}),
                metadata=metadata or {}
            )
            
            # Kafka로 메시지 전송
            future = self.producer.send(
                KAFKA_TOPIC_CHAT,
                value=message.dict(),
                key=user_id.encode('utf-8')  # 사용자 ID를 키로 사용 (파티션 분산)
            )
            
            # 전송 완료 대기
            record_metadata = future.get(timeout=10)
            
            logger.info(f"📨 채팅 메시지 전송 성공: {user_id} → {room_id} (파티션: {record_metadata.partition})")
            return True
            
        except Exception as e:
            logger.error(f"❌ 채팅 메시지 전송 실패: {e}")
            raise HTTPException(status_code=500, detail=f"채팅 메시지 전송 실패: {str(e)}")
    
    def send_user_event(self, event_type: str, user_id: str, room_id: str, message: str) -> bool:
        """
        사용자 이벤트를 Kafka로 전송 (입장/퇴장 등)
        
        Args:
            event_type: 이벤트 타입 (user_joined, user_left 등)
            user_id: 사용자 ID
            room_id: 채팅방 ID
            message: 이벤트 메시지
            
        Returns:
            bool: 전송 성공 여부
            
        Raises:
            HTTPException: 전송 실패 시
        """
        try:
            # 이벤트 스키마 생성
            event = KafkaUserEvent(
                event_type=event_type,
                user_id=user_id,
                room_id=room_id,
                message=message,
                timestamp=json.dumps({"timestamp": self._get_current_timestamp()})
            )
            
            # Kafka로 이벤트 전송
            future = self.producer.send(
                KAFKA_TOPIC_USER_EVENTS,
                value=event.dict(),
                key=f"{user_id}_{room_id}".encode('utf-8')
            )
            
            # 전송 완료 대기
            record_metadata = future.get(timeout=10)
            
            logger.info(f"👤 사용자 이벤트 전송 성공: {event_type} - {user_id} (파티션: {record_metadata.partition})")
            return True
            
        except Exception as e:
            logger.error(f"❌ 사용자 이벤트 전송 실패: {e}")
            raise HTTPException(status_code=500, detail=f"사용자 이벤트 전송 실패: {str(e)}")
    
    def send_system_event(self, event_type: str, message: str, room_id: Optional[str] = None, data: Optional[Dict[str, Any]] = None) -> bool:
        """
        시스템 이벤트를 Kafka로 전송 (알림, 공지사항 등)
        
        Args:
            event_type: 시스템 이벤트 타입
            message: 시스템 메시지
            room_id: 채팅방 ID (선택사항)
            data: 추가 데이터 (선택사항)
            
        Returns:
            bool: 전송 성공 여부
            
        Raises:
            HTTPException: 전송 실패 시
        """
        try:
            # 시스템 이벤트 데이터 생성
            system_event = {
                "event_type": event_type,
                "message": message,
                "room_id": room_id,
                "data": data or {},
                "timestamp": self._get_current_timestamp()
            }
            
            # Kafka로 시스템 이벤트 전송
            future = self.producer.send(
                KAFKA_TOPIC_SYSTEM_EVENTS,
                value=system_event,
                key=event_type.encode('utf-8')
            )
            
            # 전송 완료 대기
            record_metadata = future.get(timeout=10)
            
            logger.info(f"🔔 시스템 이벤트 전송 성공: {event_type} (파티션: {record_metadata.partition})")
            return True
            
        except Exception as e:
            logger.error(f"❌ 시스템 이벤트 전송 실패: {e}")
            raise HTTPException(status_code=500, detail=f"시스템 이벤트 전송 실패: {str(e)}")
    
    def flush(self):
        """
        모든 대기 중인 메시지를 즉시 전송
        
        이 메서드는 Producer가 보유한 모든 메시지를 즉시 Kafka로 전송합니다.
        """
        try:
            self.producer.flush()
            logger.info("✅ 모든 메시지 전송 완료")
        except Exception as e:
            logger.error(f"❌ 메시지 플러시 실패: {e}")
            raise HTTPException(status_code=500, detail=f"메시지 플러시 실패: {str(e)}")
    
    def close(self):
        """
        Kafka Producer 연결 종료
        
        리소스를 정리하고 연결을 안전하게 종료합니다.
        """
        try:
            self.producer.close()
            logger.info("✅ Kafka Producer 연결 종료")
        except Exception as e:
            logger.error(f"❌ Kafka Producer 종료 실패: {e}")
    
    def _get_current_timestamp(self) -> str:
        """
        현재 시간을 ISO 형식으로 반환
        
        Returns:
            str: ISO 형식의 현재 시간
        """
        from datetime import datetime
        return datetime.now().isoformat()

# 전역 Producer 인스턴스 (싱글톤 패턴)
_chat_producer = None

def get_chat_producer() -> ChatKafkaProducer:
    """
    전역 ChatKafkaProducer 인스턴스를 반환 (싱글톤 패턴)
    
    Returns:
        ChatKafkaProducer: Producer 인스턴스
    """
    global _chat_producer
    if _chat_producer is None:
        _chat_producer = ChatKafkaProducer()
    return _chat_producer

def close_chat_producer():
    """
    전역 ChatKafkaProducer 인스턴스를 종료
    """
    global _chat_producer
    if _chat_producer is not None:
        _chat_producer.close()
        _chat_producer = None
