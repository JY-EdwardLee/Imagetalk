"""
?�플리�??�션 ?�정
================

?�플리�??�션???�반?�인 ?�정???�의?�니??
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from pydantic_settings import BaseSettings
from typing import Optional
from .kafka_config import KAFKA_BROKER_URL, KAFKA_TOPIC_CHAT, KAFKA_TOPIC_USER_EVENTS
import logging

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    """?�플리�??�션 ?�정"""
    
    # ?�이?�베?�스 ?�정
    DB_HOST: str = "localhost"
    DB_PORT: int = 3306
    DB_USER: str = "root"
    DB_PASSWORD: str = "green78!"
    DB_NAME: str = "playcon"
    DB_CHARSET: str = "utf8mb4"
    
    # ?�이?�베?�스 URL
    @property
    def DATABASE_URL(self) -> str:
        """SQLAlchemy ?�이?�베?�스 URL ?�성"""
        return f"mysql+aiomysql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}?charset={self.DB_CHARSET}"
    
    # Kafka ?�정
    KAFKA_BROKER_URL: str = "localhost:9092"
    
    # Redis ?�정 (?�택?�항)
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: Optional[str] = None
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# ?�역 ?�정 ?�스?�스
settings = Settings()

# DATABASE_URL??별도�?export
DATABASE_URL = settings.DATABASE_URL

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    FastAPI ?�플리�??�션 ?�명주기 관�?
    
    ?�작 ?? Kafka Consumer ?�작, ?�이?�베?�스 초기??
    종료 ?? 리소???�리
    """
    # logger.info("?? 채팅 ?�비??Consumer ?�작 �?..")
    
    try:
        # ?�이?�베?�스 초기??
        import sys
        from pathlib import Path
        
        project_root = Path(__file__).parent.parent.parent.parent
        if str(project_root) not in sys.path:
            sys.path.insert(0, str(project_root))
        
        from chat.db.database import init_db
        await init_db()
        
        # Kafka Consumer ?�작
        from services.kafka_consumer_service import get_chat_consumer
        consumer = get_chat_consumer()
        import asyncio
        asyncio.create_task(consumer.start_consumer())
        
        # logger.info("??채팅 ?�비??Consumer가 ?�작?�었?�니??")
        
    except Exception as e:
        # logger.error(f"??채팅 ?�비??Consumer ?�작 ?�패: {e}")
        pass
    
    yield  # ?�플리�??�션 ?�행
    
    # 종료 ??리소???�리
    # logger.info("?�� 채팅 ?�비??Consumer 종료 �?..")
    from services.kafka_consumer_service import stop_chat_consumer
    await stop_chat_consumer()
    from chat.db.database import close_db
    await close_db()
    # logger.info("??채팅 ?�비??Consumer 종료 ?�료")
