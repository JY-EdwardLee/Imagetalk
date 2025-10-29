"""
애플리케이션 설정
================

애플리케이션의 전반적인 설정을 정의합니다.
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from pydantic_settings import BaseSettings
from typing import Optional
from .kafka_config import KAFKA_BROKER_URL, KAFKA_TOPIC_CHAT, KAFKA_TOPIC_USER_EVENTS
import logging

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    """애플리케이션 설정"""
    
    # 데이터베이스 설정
    DB_HOST: str = "localhost"
    DB_PORT: int = 3306
    DB_USER: str = "root"
    DB_PASSWORD: str = "green78!"
    DB_NAME: str = "playcon"
    DB_CHARSET: str = "utf8mb4"
    
    # 데이터베이스 URL
    @property
    def DATABASE_URL(self) -> str:
        """SQLAlchemy 데이터베이스 URL 생성"""
        return f"mysql+aiomysql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}?charset={self.DB_CHARSET}"
    
    # Kafka 설정
    KAFKA_BROKER_URL: str = "localhost:9092"
    
    # Redis 설정 (선택사항)
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: Optional[str] = None
    REDIS_DB: int = 0
    
    # JWT 설정 (auth_service와 호환성을 위해 추가)
    SECRET_KEY: str = "your-secret-key-change-this-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# 전역 설정 인스턴스
settings = Settings()

# DATABASE_URL을 별도로 export
DATABASE_URL = settings.DATABASE_URL

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    FastAPI 애플리케이션 생명주기 관리
    
    시작 시: Kafka Consumer 시작, 데이터베이스 초기화
    종료 시: 리소스 정리
    """
    # logger.info("🚀 채팅 서비스 Consumer 시작 중...")
    
    try:
        # 데이터베이스 초기화
        import sys
        from pathlib import Path
        
        project_root = Path(__file__).parent.parent.parent.parent
        if str(project_root) not in sys.path:
            sys.path.insert(0, str(project_root))
        
        from chat.db.database import init_db
        await init_db()
        
        # Redis 초기화
        try:
            # chat 디렉토리를 Python path에 추가
            chat_dir = Path(__file__).parent.parent.parent
            if str(chat_dir) not in sys.path:
                sys.path.insert(0, str(chat_dir))
            
            import redis_service
            await redis_service.init_redis()
            logger.info("✅ Redis 연결 성공")
        except Exception as e:
            logger.error(f"❌ Redis 연결 실패: {e}")
            pass
        
        # Kafka Consumer 시작
        from services.kafka_consumer_service import get_chat_consumer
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
    
    # Redis 연결 종료
    try:
        import redis_service
        await redis_service.close_redis()
    except Exception as e:
        logger.error(f"❌ Redis 종료 실패: {e}")
        pass
    
    from services.kafka_consumer_service import stop_chat_consumer
    await stop_chat_consumer()
    from chat.db.database import close_db
    await close_db()
    # logger.info("✅ 채팅 서비스 Consumer 종료 완료")
