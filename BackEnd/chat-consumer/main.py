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
from contextlib import asynccontextmanager
import asyncio
import uvicorn
from datetime import datetime
from typing import Dict, Any
import logging

# 로컬 모듈 import
from .kafka_consumer import get_chat_consumer, stop_chat_consumer
from .message_handler import get_message_handler

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 상수 정의
KAFKA_BROKER_URL = 'localhost:9092'
KAFKA_TOPIC_CHAT = 'chat-messages'
KAFKA_TOPIC_USER_EVENTS = 'user-events'
KAFKA_TOPIC_SYSTEM_EVENTS = 'system-events'

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    FastAPI 애플리케이션 생명주기 관리
    
    시작 시: Kafka Consumer 시작
    종료 시: 리소스 정리
    """
    # logger.info("🚀 채팅 서비스 Consumer 시작 중...")
    
    try:
        # Kafka Consumer 시작
        consumer = get_chat_consumer()
        asyncio.create_task(consumer.start_consumer())
        
        # logger.info("✅ 채팅 서비스 Consumer가 시작되었습니다.")
        
    except Exception as e:
        # logger.error(f"❌ 채팅 서비스 Consumer 시작 실패: {e}")
    
    yield  # 애플리케이션 실행
    
    # 종료 시 리소스 정리
    # logger.info("🛑 채팅 서비스 Consumer 종료 중...")
    await stop_chat_consumer()
    # logger.info("✅ 채팅 서비스 Consumer 종료 완료")

# FastAPI 앱 생성
app = FastAPI(
    title="Chat Consumer Service",
    description="Kafka 메시지 소비자 - 백그라운드 메시지 처리",
    version="1.0.0",
    lifespan=lifespan
)

# 전역 인스턴스들
consumer = None
message_handler = None

@app.get("/")
async def root():
    """
    소비자 서비스 루트 엔드포인트
    """
    global consumer
    if consumer is None:
        consumer = get_chat_consumer()
    
    return {
        "service": "Chat Consumer Service",
        "status": "running",
        "port": 8002,
        "kafka_topics": [KAFKA_TOPIC_CHAT, KAFKA_TOPIC_USER_EVENTS, KAFKA_TOPIC_SYSTEM_EVENTS],
        "kafka_broker": KAFKA_BROKER_URL,
        "consumer_running": consumer.is_running() if consumer else False
    }

@app.get("/health")
async def health_check():
    """
    헬스 체크 엔드포인트
    서비스 상태와 메시지 처리 통계를 반환
    """
    global consumer, message_handler
    if consumer is None:
        consumer = get_chat_consumer()
    if message_handler is None:
        message_handler = get_message_handler()
    
    consumer_stats = consumer.get_stats() if consumer else {}
    handler_stats = message_handler.get_handler_stats() if message_handler else {}
    
    return {
        "status": "healthy",
        "service": "chat-consumer",
        "consumer_running": consumer.is_running() if consumer else False,
        "kafka_connected": consumer.consumer is not None if consumer else False,
        "consumer_stats": consumer_stats,
        "handler_stats": handler_stats
    }

@app.get("/api/consumer/stats")
async def get_consumer_stats():
    """
    소비자 통계 조회
    """
    global consumer, message_handler
    if consumer is None:
        consumer = get_chat_consumer()
    if message_handler is None:
        message_handler = get_message_handler()
    
    consumer_stats = consumer.get_stats() if consumer else {}
    handler_stats = message_handler.get_handler_stats() if message_handler else {}
    
    return {
        "consumer_stats": consumer_stats,
        "handler_stats": handler_stats,
        "kafka_topics": [KAFKA_TOPIC_CHAT, KAFKA_TOPIC_USER_EVENTS, KAFKA_TOPIC_SYSTEM_EVENTS],
        "bootstrap_servers": KAFKA_BROKER_URL
    }

@app.post("/api/consumer/restart")
async def restart_consumer():
    """
    소비자 재시작 (개발/테스트용)
    """
    global consumer
    try:
        if consumer:
            await consumer.stop_consumer()
            await asyncio.sleep(1)  # 잠시 대기
        
        consumer = get_chat_consumer()
        asyncio.create_task(consumer.start_consumer())
        
        return {
            "message": "Consumer가 재시작되었습니다.",
            "status": "success"
        }
    except Exception as e:
        # logger.error(f"❌ Consumer 재시작 실패: {e}")
        return {
            "message": f"Consumer 재시작 실패: {str(e)}",
            "status": "error"
        }

@app.post("/api/consumer/stop")
async def stop_consumer():
    """
    소비자 중지 (개발/테스트용)
    """
    global consumer
    try:
        if consumer:
            await consumer.stop_consumer()
            consumer = None
        
        return {
            "message": "Consumer가 중지되었습니다.",
            "status": "success"
        }
    except Exception as e:
        # logger.error(f"❌ Consumer 중지 실패: {e}")
        return {
            "message": f"Consumer 중지 실패: {str(e)}",
            "status": "error"
        }

@app.get("/api/consumer/status")
async def get_consumer_status():
    """
    소비자 상태 조회
    """
    global consumer
    if consumer is None:
        consumer = get_chat_consumer()
    
    return {
        "is_running": consumer.is_running() if consumer else False,
        "stats": consumer.get_stats() if consumer else {},
        "kafka_broker": KAFKA_BROKER_URL,
        "topics": [KAFKA_TOPIC_CHAT, KAFKA_TOPIC_USER_EVENTS, KAFKA_TOPIC_SYSTEM_EVENTS]
    }

if __name__ == "__main__":
    """
    채팅 소비자 서비스 실행
    포트: 8002
    """
    # print("🚀 채팅 소비자 서비스 시작 중...")
    # print("📍 서비스 정보:")
    # print(f"   - URL: http://localhost:8002")
    # print(f"   - Kafka Broker: {KAFKA_BROKER_URL}")
    # print(f"   - Kafka Topics: {KAFKA_TOPIC_CHAT}, {KAFKA_TOPIC_USER_EVENTS}, {KAFKA_TOPIC_SYSTEM_EVENTS}")
    # print("\n🔗 테스트 URL:")
    # print("   - http://localhost:8002/ (서비스 상태)")
    # print("   - http://localhost:8002/health (헬스 체크)")
    # print("   - http://localhost:8002/api/consumer/stats (소비자 통계)")
    # print("   - http://localhost:8002/api/consumer/status (소비자 상태)")
    # print("\n🔧 관리 API:")
    # print("   - POST http://localhost:8002/api/consumer/restart (재시작)")
    # print("   - POST http://localhost:8002/api/consumer/stop (중지)")
    # print("\n⚠️  주의사항:")
    # print("   - Kafka 서버가 실행 중이어야 합니다.")
    # print("   - 이 서비스는 백그라운드에서 메시지를 처리합니다.")
    # print("   - Producer에서 메시지를 보내면 자동으로 처리됩니다.")
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8002,
        reload=True,
        log_level="info"
    )