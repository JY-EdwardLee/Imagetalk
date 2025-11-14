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
    DB_HOST: str
    DB_PORT: int
    DB_USER: str
    DB_PASSWORD: str
    DB_NAME: str
    DB_CHARSET: str = "utf8mb4"
    
    # 데이터베이스 URL
    @property
    def DATABASE_URL(self) -> str:
        """SQLAlchemy 데이터베이스 URL 생성"""
        return f"mysql+aiomysql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}?charset={self.DB_CHARSET}"
    
    # Kafka 설정
    KAFKA_BROKER_URL: str
    
    # Redis 설정
    REDIS_HOST: str
    REDIS_PORT: int
    REDIS_PASSWORD: Optional[str] = None
    REDIS_DB: int

    # Media Producer Base URL (REST 업로드 용)
    MEDIA_BASE_URL: Optional[str] = None
    
    # Chat Producer Base URL (회원 탈퇴 시 데이터 정리용)
    CHAT_PRODUCER_URL: Optional[str] = None

    # Consumer 캐시 토글 (현재 기본 비활성화)
    # CONSUMER_CACHE_ENABLED: bool = False
    
    # JWT 설정 (auth_service와 호환성을 위해 추가)
    SECRET_KEY: str
    ALGORITHM: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"  # 알 수 없는 환경 변수 무시 (KAFKA_CONSUMER_GROUP_ID 등은 kafka_config.py에서 직접 처리)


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
        
        from db.database import init_db
        await init_db()
        
        # Redis 초기화
        try:
            # chat 디렉토리를 Python path에 추가
            chat_dir = Path(__file__).parent.parent.parent
            if str(chat_dir) not in sys.path:
                sys.path.insert(0, str(chat_dir))
            
            # redis_service 모듈 import 시도
            try:
                import redis_service
                await redis_service.init_redis()
                logger.info("✅ Redis 연결 성공")
            except ImportError as e:
                logger.warning(f"⚠️ redis_service 모듈을 찾을 수 없습니다: {e}")
                logger.warning("⚠️ Redis 기능이 비활성화됩니다.")
            except Exception as e:
                logger.error(f"❌ Redis 연결 실패: {e}")
                logger.warning("⚠️ Redis 기능이 비활성화됩니다.")
        except Exception as e:
            logger.error(f"❌ Redis 초기화 실패: {e}")
            logger.warning("⚠️ Redis 기능이 비활성화됩니다.")
        
        # Kafka Consumer 시작
        try:
            from services.kafka_consumer_service import get_chat_consumer
            import asyncio
            consumer = get_chat_consumer()
            
            # 이미 실행 중이면 중복 실행 방지
            if consumer.running:
                logger.warning("⚠️ Kafka Consumer가 이미 실행 중입니다. 중복 실행을 방지합니다.")
            else:
                logger.info("🚀 Kafka Consumer 태스크 생성 중...")
                task = asyncio.create_task(consumer.start_consumer())
                logger.info(f"✅ Kafka Consumer 태스크 생성 완료: {task}")
                # 태스크가 시작될 때까지 잠시 대기
                await asyncio.sleep(0.1)
        except Exception as e:
            logger.error(f"❌ Kafka Consumer 시작 실패: {e}")
            import traceback
            logger.error(traceback.format_exc())
        
        logger.info("✅ 채팅 서비스 Consumer 초기화 완료")
        
    except Exception as e:
        logger.error(f"❌ 채팅 서비스 Consumer 시작 실패: {e}")
        import traceback
        logger.error(traceback.format_exc())
    
    yield  # 애플리케이션 실행
    
    # 종료 시 리소스 정리
    # logger.info("🛑 채팅 서비스 Consumer 종료 중...")
    
    # Redis 연결 종료
    try:
        import sys
        from pathlib import Path
        
        # chat 디렉토리를 Python path에 추가
        chat_dir = Path(__file__).parent.parent.parent
        if str(chat_dir) not in sys.path:
            sys.path.insert(0, str(chat_dir))
        
        try:
            import redis_service
            await redis_service.close_redis()
            logger.info("✅ Redis 연결 종료 완료")
        except ImportError:
            logger.warning("⚠️ redis_service 모듈을 찾을 수 없습니다. 종료를 건너뜁니다.")
        except Exception as e:
            logger.error(f"❌ Redis 종료 실패: {e}")
    except Exception as e:
        logger.error(f"❌ Redis 종료 실패: {e}")
    
    from services.kafka_consumer_service import stop_chat_consumer
    await stop_chat_consumer()
    from db.database import close_db
    await close_db()
    # logger.info("✅ 채팅 서비스 Consumer 종료 완료")
