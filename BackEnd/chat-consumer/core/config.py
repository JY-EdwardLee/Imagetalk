"""
애플리케이션 설정
================

애플리케이션의 전반적인 설정을 정의합니다.
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from .kafka_config import KAFKA_BROKER_URL, KAFKA_TOPIC_CHAT, KAFKA_TOPIC_USER_EVENTS, KAFKA_TOPIC_SYSTEM_EVENTS
import logging

logger = logging.getLogger(__name__)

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
        from ..services.kafka_consumer_service import get_chat_consumer
        consumer = get_chat_consumer()
        import asyncio
        asyncio.create_task(consumer.start_consumer())
        
        # logger.info("✅ 채팅 서비스 Consumer가 시작되었습니다.")
        
    except Exception as e:
        # logger.error(f"❌ 채팅 서비스 Consumer 시작 실패: {e}")
        pass
    
    yield  # 애플리케이션 실행
    
    # 종료 시 리소스 정리
    # logger.info("🛑 채팅 서비스 Consumer 종료 중...")
    from ..services.kafka_consumer_service import stop_chat_consumer
    await stop_chat_consumer()
    # logger.info("✅ 채팅 서비스 Consumer 종료 완료")
