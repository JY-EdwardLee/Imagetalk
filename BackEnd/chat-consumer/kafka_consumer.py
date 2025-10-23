"""
채팅 서비스 Kafka Consumer
=========================

이 파일은 채팅 서비스에서 Kafka로부터 메시지를 수신하는 Consumer 로직을 담당합니다.

주요 기능:
1. Kafka Consumer 연결 관리
2. 채팅 메시지 수신 및 처리
3. 사용자 이벤트 수신 및 처리
4. 시스템 이벤트 수신 및 처리

사용 예시:
    from kafka_consumer import ChatKafkaConsumer
    
    consumer = ChatKafkaConsumer()
    await consumer.start_consumer()
"""

from kafka import KafkaConsumer
from fastapi import HTTPException
import json
import asyncio
import logging
from typing import Dict, Any, Optional, Callable
from datetime import datetime

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 상수 정의
KAFKA_BROKER_URL = 'localhost:9092'           # Kafka 브로커 주소
KAFKA_TOPIC_CHAT = 'chat-messages'            # 채팅 메시지 토픽
KAFKA_TOPIC_USER_EVENTS = 'user-events'       # 사용자 이벤트 토픽
KAFKA_TOPIC_SYSTEM_EVENTS = 'system-events'   # 시스템 이벤트 토픽
CONSUMER_GROUP_ID = 'chat-consumer-group'     # Consumer 그룹 ID

class ChatKafkaConsumer:
    """
    채팅 서비스용 Kafka Consumer 클래스
    
    이 클래스는 채팅 서비스에서 발생하는 모든 이벤트를 Kafka로부터 수신합니다.
    
    주요 기능:
    - 채팅 메시지 수신 및 처리
    - 사용자 이벤트 수신 및 처리 (입장/퇴장)
    - 시스템 이벤트 수신 및 처리 (알림, 공지)
    - 연결 상태 관리
    """
    
    def __init__(self):
        """
        Kafka Consumer 초기화
        
        Kafka 브로커에 연결하고 필요한 설정을 수행합니다.
        """
        self.consumer = None
        self.running = False
        self.message_handlers = {
            'chat_messages': self._handle_chat_message,
            'user_events': self._handle_user_event,
            'system_events': self._handle_system_event
        }
        
        # 메시지 처리 통계
        self.stats = {
            "total_processed": 0,
            "chat_messages": 0,
            "user_events": 0,
            "system_events": 0,
            "errors": 0,
            "last_processed": None
        }
    
    async def start_consumer(self):
        """
        Kafka Consumer 시작
        
        Consumer를 시작하고 메시지 처리를 시작합니다.
        """
        try:
            # JSON 역직렬화 함수
            def json_deserializer(message):
                """메시지를 JSON으로 역직렬화"""
                if message is None:
                    return None
                try:
                    return json.loads(message.decode('utf-8'))
                except Exception as e:
                    # logger.error(f"❌ JSON 역직렬화 실패: {e}")
                    return None
            
            # Kafka Consumer 생성
            self.consumer = KafkaConsumer(
                KAFKA_TOPIC_CHAT,
                KAFKA_TOPIC_USER_EVENTS,
                KAFKA_TOPIC_SYSTEM_EVENTS,
                bootstrap_servers=[KAFKA_BROKER_URL],
                value_deserializer=json_deserializer,
                group_id=CONSUMER_GROUP_ID,
                auto_offset_reset='latest',  # 가장 최근 메시지부터 읽기
                enable_auto_commit=True,     # 자동 커밋 활성화
                consumer_timeout_ms=1000,    # 1초 타임아웃
                max_poll_records=10,         # 한 번에 최대 10개 메시지 처리
                session_timeout_ms=30000,    # 세션 타임아웃 30초
                heartbeat_interval_ms=10000  # 하트비트 간격 10초
            )
            
            self.running = True
            # logger.info(f"✅ Kafka Consumer 시작 성공: {KAFKA_BROKER_URL}")
            # logger.info(f"📡 구독 토픽: {KAFKA_TOPIC_CHAT}, {KAFKA_TOPIC_USER_EVENTS}, {KAFKA_TOPIC_SYSTEM_EVENTS}")
            
            # 메시지 처리 루프 시작
            await self._process_messages()
            
        except Exception as e:
            # logger.error(f"❌ Kafka Consumer 시작 실패: {e}")
            self.running = False
            raise HTTPException(status_code=500, detail=f"Kafka Consumer 시작 실패: {str(e)}")
    
    async def _process_messages(self):
        """
        Kafka 메시지 처리 루프
        
        지속적으로 메시지를 수신하고 처리합니다.
        """
        try:
            while self.running:
                try:
                    # 메시지 폴링 (1초 타임아웃)
                    message_batch = self.consumer.poll(timeout_ms=1000)
                    
                    if message_batch:
                        # 배치로 받은 메시지들을 처리
                        for topic_partition, messages in message_batch.items():
                            topic = topic_partition.topic
                            
                            for message in messages:
                                if not self.running:
                                    break
                                
                                await self._handle_message(topic, message)
                    
                    # 짧은 대기 (CPU 사용량 조절)
                    await asyncio.sleep(0.1)
                    
                except Exception as e:
                    # logger.error(f"❌ 메시지 폴링 중 오류: {e}")
                    self.stats["errors"] += 1
                    await asyncio.sleep(1)  # 오류 시 1초 대기
                    
        except Exception as e:
            # logger.error(f"❌ 메시지 처리 루프 오류: {e}")
            self.stats["errors"] += 1
        finally:
            # logger.info("🛑 메시지 처리 루프 종료")
    
    async def _handle_message(self, topic: str, message):
        """
        개별 메시지 처리
        
        Args:
            topic: 메시지가 온 토픽
            message: Kafka 메시지 객체
        """
        try:
            data = message.value
            if not data:
                return
            
            timestamp = datetime.now()
            
            # logger.info(f"📨 메시지 수신: {topic} - {data}")
            
            # 토픽별 메시지 처리
            if topic == KAFKA_TOPIC_CHAT:
                await self._handle_chat_message(data)
                self.stats["chat_messages"] += 1
                
            elif topic == KAFKA_TOPIC_USER_EVENTS:
                await self._handle_user_event(data)
                self.stats["user_events"] += 1
                
            elif topic == KAFKA_TOPIC_SYSTEM_EVENTS:
                await self._handle_system_event(data)
                self.stats["system_events"] += 1
            
            # 통계 업데이트
            self.stats["total_processed"] += 1
            self.stats["last_processed"] = timestamp.isoformat()
            
            # logger.info(f"✅ 메시지 처리 완료: {topic}")
            
        except Exception as e:
            # logger.error(f"❌ 메시지 처리 실패: {e}")
            self.stats["errors"] += 1
    
    async def _handle_chat_message(self, data: Dict[str, Any]):
        """
        채팅 메시지 처리
        
        Args:
            data: 메시지 데이터
        """
        try:
            # logger.info(f"💬 채팅 메시지 처리: {data}")
            
            # TODO: MySQL에 메시지 저장
            # await self._save_message_to_mysql(data)
            
            # TODO: Redis 캐시 업데이트
            # await self._update_redis_cache(data)
            
            # TODO: 실시간 알림 처리
            # await self._send_realtime_notification(data)
            
            # TODO: 메시지 분석 (스팸 필터링, 키워드 추출 등)
            # await self._analyze_message(data)
            
        except Exception as e:
            # logger.error(f"❌ 채팅 메시지 처리 실패: {e}")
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
            room_id = data.get("room_id", "unknown")
            
            # logger.info(f"👤 사용자 이벤트 처리: {event_type} - {user_id} ({room_id})")
            
            if event_type == "user_joined":
                await self._process_user_joined(data)
            elif event_type == "user_left":
                await self._process_user_left(data)
            
            # TODO: 사용자 활동 로그 저장
            # await self._log_user_activity(data)
            
        except Exception as e:
            # logger.error(f"❌ 사용자 이벤트 처리 실패: {e}")
            self.stats["errors"] += 1
    
    async def _handle_system_event(self, data: Dict[str, Any]):
        """
        시스템 이벤트 처리 (알림, 공지사항 등)
        
        Args:
            data: 시스템 이벤트 데이터
        """
        try:
            event_type = data.get("event_type", "unknown")
            message = data.get("message", "")
            room_id = data.get("room_id")
            
            # logger.info(f"🔔 시스템 이벤트 처리: {event_type} - {message}")
            
            # TODO: 시스템 알림 처리
            # await self._process_system_notification(data)
            
            # TODO: 관리자 알림
            # await self._notify_administrators(data)
            
        except Exception as e:
            # logger.error(f"❌ 시스템 이벤트 처리 실패: {e}")
            self.stats["errors"] += 1
    
    async def _process_user_joined(self, data: Dict[str, Any]):
        """사용자 입장 처리"""
        try:
            user_id = data.get("user_id")
            room_id = data.get("room_id")
            
            # logger.info(f"👋 사용자 입장: {user_id} → {room_id}")
            
            # TODO: 사용자 온라인 상태 업데이트
            # await self._update_user_online_status(user_id, True)
            
            # TODO: 채팅방 사용자 수 업데이트
            # await self._update_room_user_count(room_id)
            
        except Exception as e:
            # logger.error(f"❌ 사용자 입장 처리 실패: {e}")
    
    async def _process_user_left(self, data: Dict[str, Any]):
        """사용자 퇴장 처리"""
        try:
            user_id = data.get("user_id")
            room_id = data.get("room_id")
            
            # logger.info(f"👋 사용자 퇴장: {user_id} ← {room_id}")
            
            # TODO: 사용자 오프라인 상태 업데이트
            # await self._update_user_online_status(user_id, False)
            
            # TODO: 채팅방 사용자 수 업데이트
            # await self._update_room_user_count(room_id)
            
        except Exception as e:
            # logger.error(f"❌ 사용자 퇴장 처리 실패: {e}")
    
    async def stop_consumer(self):
        """
        Kafka Consumer 중지
        
        Consumer를 안전하게 중지하고 리소스를 정리합니다.
        """
        try:
            self.running = False
            
            if self.consumer:
                self.consumer.close()
                # logger.info("✅ Kafka Consumer 연결 종료")
            
            # logger.info("🛑 Kafka Consumer가 중지되었습니다.")
            
        except Exception as e:
            # logger.error(f"❌ Kafka Consumer 종료 실패: {e}")
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Consumer 통계 반환
        
        Returns:
            Dict[str, Any]: 처리 통계 정보
        """
        return {
            "consumer_stats": self.stats,
            "kafka_topics": [KAFKA_TOPIC_CHAT, KAFKA_TOPIC_USER_EVENTS, KAFKA_TOPIC_SYSTEM_EVENTS],
            "bootstrap_servers": KAFKA_BROKER_URL,
            "consumer_group": CONSUMER_GROUP_ID,
            "is_running": self.running
        }
    
    def is_running(self) -> bool:
        """
        Consumer 실행 상태 확인
        
        Returns:
            bool: 실행 중이면 True, 아니면 False
        """
        return self.running

# 전역 Consumer 인스턴스 (싱글톤 패턴)
_chat_consumer = None

def get_chat_consumer() -> ChatKafkaConsumer:
    """
    전역 ChatKafkaConsumer 인스턴스를 반환 (싱글톤 패턴)
    
    Returns:
        ChatKafkaConsumer: Consumer 인스턴스
    """
    global _chat_consumer
    if _chat_consumer is None:
        _chat_consumer = ChatKafkaConsumer()
    return _chat_consumer

async def stop_chat_consumer():
    """
    전역 ChatKafkaConsumer 인스턴스를 중지
    """
    global _chat_consumer
    if _chat_consumer is not None:
        await _chat_consumer.stop_consumer()
        _chat_consumer = None
