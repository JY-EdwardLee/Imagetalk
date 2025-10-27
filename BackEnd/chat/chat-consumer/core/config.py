"""
? í”Œë¦¬ì??´ì…˜ ?¤ì •
================

? í”Œë¦¬ì??´ì…˜???„ë°˜?ì¸ ?¤ì •???•ì˜?©ë‹ˆ??
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from pydantic_settings import BaseSettings
from typing import Optional
from .kafka_config import KAFKA_BROKER_URL, KAFKA_TOPIC_CHAT, KAFKA_TOPIC_USER_EVENTS
import logging

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    """? í”Œë¦¬ì??´ì…˜ ?¤ì •"""
    
    # ?°ì´?°ë² ?´ìŠ¤ ?¤ì •
    DB_HOST: str = "localhost"
    DB_PORT: int = 3306
    DB_USER: str = "root"
    DB_PASSWORD: str = "green78!"
    DB_NAME: str = "playcon"
    DB_CHARSET: str = "utf8mb4"
    
    # ?°ì´?°ë² ?´ìŠ¤ URL
    @property
    def DATABASE_URL(self) -> str:
        """SQLAlchemy ?°ì´?°ë² ?´ìŠ¤ URL ?ì„±"""
        return f"mysql+aiomysql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}?charset={self.DB_CHARSET}"
    
    # Kafka ?¤ì •
    KAFKA_BROKER_URL: str = "localhost:9092"
    
    # Redis ?¤ì • (? íƒ?¬í•­)
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: Optional[str] = None
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# ?„ì—­ ?¤ì • ?¸ìŠ¤?´ìŠ¤
settings = Settings()

# DATABASE_URL??ë³„ë„ë¡?export
DATABASE_URL = settings.DATABASE_URL

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    FastAPI ? í”Œë¦¬ì??´ì…˜ ?ëª…ì£¼ê¸° ê´€ë¦?
    
    ?œì‘ ?? Kafka Consumer ?œì‘, ?°ì´?°ë² ?´ìŠ¤ ì´ˆê¸°??
    ì¢…ë£Œ ?? ë¦¬ì†Œ???•ë¦¬
    """
    # logger.info("?? ì±„íŒ… ?œë¹„??Consumer ?œì‘ ì¤?..")
    
    try:
        # ?°ì´?°ë² ?´ìŠ¤ ì´ˆê¸°??
        from db.database import init_db
        await init_db()
        
        # Kafka Consumer ?œì‘
        from services.kafka_consumer_service import get_chat_consumer
        consumer = get_chat_consumer()
        import asyncio
        asyncio.create_task(consumer.start_consumer())
        
        # logger.info("??ì±„íŒ… ?œë¹„??Consumerê°€ ?œì‘?˜ì—ˆ?µë‹ˆ??")
        
    except Exception as e:
        # logger.error(f"??ì±„íŒ… ?œë¹„??Consumer ?œì‘ ?¤íŒ¨: {e}")
        pass
    
    yield  # ? í”Œë¦¬ì??´ì…˜ ?¤í–‰
    
    # ì¢…ë£Œ ??ë¦¬ì†Œ???•ë¦¬
    # logger.info("?›‘ ì±„íŒ… ?œë¹„??Consumer ì¢…ë£Œ ì¤?..")
    from services.kafka_consumer_service import stop_chat_consumer
    await stop_chat_consumer()
    from db.database import close_db
    await close_db()
    # logger.info("??ì±„íŒ… ?œë¹„??Consumer ì¢…ë£Œ ?„ë£Œ")
