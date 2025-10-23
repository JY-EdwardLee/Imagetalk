"""
채팅 소비자 서비스 - Kafka 메시지 처리
====================================

이 서비스는 Kafka에서 메시지를 받아서 처리하는 소비자입니다.

주요 기능:
1. Kafka 메시지 수신
2. 메시지 저장 (MySQL)
3. 캐시 업데이트 (Redis)
4. 알림 처리

포트: 8002
역할: 백그라운드 메시지 처리
"""

from fastapi import FastAPI
from kafka import KafkaConsumer
import json
import asyncio
import uvicorn
from datetime import datetime
from typing import Dict, Any
import logging

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# FastAPI 앱 생성
app = FastAPI(
    title="Chat Consumer Service",
    description="Kafka 메시지 소비자 - 백그라운드 메시지 처리",
    version="1.0.0"
)

# Kafka 설정
KAFKA_BOOTSTRAP_SERVERS = ['localhost:9092']
KAFKA_TOPICS = ['chat-messages', 'user-events', 'system-events']

# 메시지 처리 통계
message_stats = {
    "total_processed": 0,
    "chat_messages": 0,
    "user_events": 0,
    "system_events": 0,
    "errors": 0,
    "last_processed": None
}

class ChatMessageConsumer:
    """
    Kafka 메시지 소비자 클래스
    
    역할:
    1. Kafka에서 메시지 수신
    2. 메시지 타입별 처리
    3. 데이터베이스 저장
    4. 캐시 업데이트
    """
    
    def __init__(self):
        self.consumer = None
        self.running = False
    
    async def start_consumer(self):
        """
        Kafka 소비자 시작
        """
        try:
            # Kafka Consumer 생성
            self.consumer = KafkaConsumer(
                *KAFKA_TOPICS,
                bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
                value_deserializer=lambda x: json.loads(x.decode('utf-8')),
                group_id='chat-consumer-group',
                auto_offset_reset='latest',
                enable_auto_commit=True
            )
            
            self.running = True
            logger.info("✅ Kafka Consumer가 시작되었습니다.")
            
            # 메시지 처리 루프
            await self.process_messages()
            
        except Exception as e:
            logger.error(f"❌ Kafka Consumer 시작 실패: {e}")
            self.running = False
    
    async def process_messages(self):
        """
        Kafka 메시지 처리 루프
        """
        try:
            for message in self.consumer:
                if not self.running:
                    break
                
                await self.handle_message(message)
                
        except Exception as e:
            logger.error(f"❌ 메시지 처리 중 오류: {e}")
            message_stats["errors"] += 1
    
    async def handle_message(self, message):
        """
        개별 메시지 처리
        
        Args:
            message: Kafka 메시지 객체
        """
        try:
            topic = message.topic
            data = message.value
            timestamp = datetime.now()
            
            logger.info(f"📨 메시지 수신: {topic} - {data}")
            
            # 토픽별 메시지 처리
            if topic == 'chat-messages':
                await self.handle_chat_message(data)
                message_stats["chat_messages"] += 1
                
            elif topic == 'user-events':
                await self.handle_user_event(data)
                message_stats["user_events"] += 1
                
            elif topic == 'system-events':
                await self.handle_system_event(data)
                message_stats["system_events"] += 1
            
            # 통계 업데이트
            message_stats["total_processed"] += 1
            message_stats["last_processed"] = timestamp.isoformat()
            
            logger.info(f"✅ 메시지 처리 완료: {topic}")
            
        except Exception as e:
            logger.error(f"❌ 메시지 처리 실패: {e}")
            message_stats["errors"] += 1
    
    async def handle_chat_message(self, data: Dict[str, Any]):
        """
        채팅 메시지 처리
        
        Args:
            data: 메시지 데이터
        """
        try:
            # 여기서 실제로는 MySQL에 저장하고 Redis 캐시를 업데이트합니다
            logger.info(f"💬 채팅 메시지 처리: {data}")
            
            # TODO: MySQL에 메시지 저장
            # await save_message_to_mysql(data)
            
            # TODO: Redis 캐시 업데이트
            # await update_redis_cache(data)
            
            # TODO: 실시간 알림 처리
            # await send_realtime_notification(data)
            
        except Exception as e:
            logger.error(f"❌ 채팅 메시지 처리 실패: {e}")
    
    async def handle_user_event(self, data: Dict[str, Any]):
        """
        사용자 이벤트 처리 (입장/퇴장 등)
        
        Args:
            data: 이벤트 데이터
        """
        try:
            event_type = data.get("type", "unknown")
            user_id = data.get("user_id", "unknown")
            
            logger.info(f"👤 사용자 이벤트 처리: {event_type} - {user_id}")
            
            if event_type == "user_joined":
                # 사용자 입장 처리
                await self.process_user_joined(data)
            elif event_type == "user_left":
                # 사용자 퇴장 처리
                await self.process_user_left(data)
            
        except Exception as e:
            logger.error(f"❌ 사용자 이벤트 처리 실패: {e}")
    
    async def handle_system_event(self, data: Dict[str, Any]):
        """
        시스템 이벤트 처리 (알림, 공지사항 등)
        
        Args:
            data: 시스템 이벤트 데이터
        """
        try:
            event_type = data.get("type", "unknown")
            logger.info(f"🔔 시스템 이벤트 처리: {event_type}")
            
            # TODO: 시스템 알림 처리
            # await process_system_notification(data)
            
        except Exception as e:
            logger.error(f"❌ 시스템 이벤트 처리 실패: {e}")
    
    async def process_user_joined(self, data: Dict[str, Any]):
        """사용자 입장 처리"""
        logger.info(f"👋 사용자 입장: {data}")
        # TODO: 실제 입장 처리 로직
    
    async def process_user_left(self, data: Dict[str, Any]):
        """사용자 퇴장 처리"""
        logger.info(f"👋 사용자 퇴장: {data}")
        # TODO: 실제 퇴장 처리 로직
    
    async def stop_consumer(self):
        """
        Kafka 소비자 중지
        """
        self.running = False
        if self.consumer:
            self.consumer.close()
        logger.info("🛑 Kafka Consumer가 중지되었습니다.")

# 전역 소비자 인스턴스
consumer = ChatMessageConsumer()

@app.on_event("startup")
async def startup_event():
    """
    서비스 시작 시 실행되는 이벤트
    Kafka Consumer를 백그라운드에서 시작
    """
    logger.info("🚀 Chat Consumer Service 시작 중...")
    
    # 백그라운드에서 Kafka Consumer 시작
    asyncio.create_task(consumer.start_consumer())
    
    logger.info("✅ Chat Consumer Service가 시작되었습니다.")

@app.on_event("shutdown")
async def shutdown_event():
    """
    서비스 종료 시 실행되는 이벤트
    Kafka Consumer 정리
    """
    logger.info("🛑 Chat Consumer Service 종료 중...")
    await consumer.stop_consumer()
    logger.info("✅ Chat Consumer Service가 종료되었습니다.")

@app.get("/")
async def root():
    """
    소비자 서비스 루트 엔드포인트
    """
    return {
        "service": "Chat Consumer Service",
        "status": "running",
        "port": 8002,
        "kafka_topics": KAFKA_TOPICS,
        "consumer_running": consumer.running
    }

@app.get("/health")
async def health_check():
    """
    헬스 체크 엔드포인트
    서비스 상태와 메시지 처리 통계를 반환
    """
    return {
        "status": "healthy",
        "service": "chat-consumer",
        "consumer_running": consumer.running,
        "kafka_connected": consumer.consumer is not None,
        "message_stats": message_stats
    }

@app.get("/api/consumer/stats")
async def get_consumer_stats():
    """
    소비자 통계 조회
    """
    return {
        "consumer_stats": message_stats,
        "kafka_topics": KAFKA_TOPICS,
        "bootstrap_servers": KAFKA_BOOTSTRAP_SERVERS
    }

@app.post("/api/consumer/restart")
async def restart_consumer():
    """
    소비자 재시작 (개발/테스트용)
    """
    try:
        await consumer.stop_consumer()
        await asyncio.sleep(1)  # 잠시 대기
        asyncio.create_task(consumer.start_consumer())
        
        return {
            "message": "Consumer가 재시작되었습니다.",
            "status": "success"
        }
    except Exception as e:
        return {
            "message": f"Consumer 재시작 실패: {str(e)}",
            "status": "error"
        }

if __name__ == "__main__":
    """
    채팅 소비자 서비스 실행
    포트: 8002
    """
    print("🚀 채팅 소비자 서비스 시작 중...")
    print("📍 서비스 정보:")
    print("   - URL: http://localhost:8002")
    print("   - Kafka Topics:", KAFKA_TOPICS)
    print("   - Bootstrap Servers:", KAFKA_BOOTSTRAP_SERVERS)
    print("\n🔗 테스트 URL:")
    print("   - http://localhost:8002/ (서비스 상태)")
    print("   - http://localhost:8002/health (헬스 체크)")
    print("   - http://localhost:8002/api/consumer/stats (소비자 통계)")
    print("\n⚠️  주의사항:")
    print("   - Kafka 서버가 실행 중이어야 합니다.")
    print("   - 이 서비스는 백그라운드에서 메시지를 처리합니다.")
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8002,
        reload=True,
        log_level="info"
    )