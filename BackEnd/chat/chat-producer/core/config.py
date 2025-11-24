"""
애플리케이션 설정
================

애플리케이션의 전반적인 설정을 정의합니다.
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from kafka.admin import NewTopic, KafkaAdminClient
from pydantic_settings import BaseSettings
from typing import Optional
from .kafka_config import (
    KAFKA_BROKER_URL, 
    KAFKA_TOPIC_CHAT, 
    KAFKA_TOPIC_USER_EVENTS,
    KAFKA_TOPIC_CANVAS,
    KAFKA_TOPIC_CHAT_REPLY,
    KAFKA_ADMIN_CLIENT_ID
)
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

    # Media Producer Base URL (이미지 업로드용)
    MEDIA_BASE_URL: Optional[str] = None
    
    # Media File Base URL (정적 파일 서버 URL, 이미지 다운로드용)
    # nginx를 통해 제공되는 경우: https://ssafy-playcon.co.kr
    # 내부 서비스 간 통신: http://media-producer:8080 (media-producer가 정적 파일 제공하는 경우)
    MEDIA_FILE_BASE_URL: Optional[str] = None
    
    # Auth Service Base URL (알림 저장용)
    AUTH_SERVICE_URL: Optional[str] = None
    
    # Query Service Base URL (스케줄 조회용)
    QUERY_SERVICE_URL: Optional[str] = None

    # Producer 캐시 토글
    # PRODUCER_CACHE_ENABLED: bool = False
    
    # JWT 설정 (auth_service와 호환성을 위해 추가)
    SECRET_KEY: str
    ALGORITHM: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra="ignore"


# 전역 설정 인스턴스
settings = Settings()

# DATABASE_URL을 별도로 export
DATABASE_URL = settings.DATABASE_URL

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    FastAPI 애플리케이션 생명주기 관리
    
    시작 시: Kafka 토픽 생성, 데이터베이스 초기화
    종료 시: 리소스 정리
    """
    # logger.info("🚀 채팅 서비스 Producer 시작 중...")
    
    try:
        # 데이터베이스 초기화
        import sys
        from pathlib import Path
        
        project_root = Path(__file__).parent.parent.parent.parent
        if str(project_root) not in sys.path:
            sys.path.insert(0, str(project_root))
        
        from db.database import init_db
        await init_db()
        
        # Redis 초기화 (로컬 모듈 사용)
        try:
            from redis_service import init_redis
            await init_redis()
            logger.info("✅ Redis 연결 성공")
        except Exception as e:
            logger.error(f"❌ Redis 초기화 실패: {e}")
            logger.warning("⚠️ Redis 기능이 비활성화됩니다.")
        
        # Kafka Admin Client 생성
        admin_client = KafkaAdminClient(
            bootstrap_servers=KAFKA_BROKER_URL,
            client_id=KAFKA_ADMIN_CLIENT_ID
        )
        
        # 필요한 토픽들 생성
        topics_to_create = []
        
        # 채팅 메시지 토픽
        if KAFKA_TOPIC_CHAT not in admin_client.list_topics():
            topics_to_create.append(NewTopic(
                name=KAFKA_TOPIC_CHAT,
                num_partitions=3,  # 3개 파티션으로 분산 처리
                replication_factor=1
            ))
        
        # 사용자 이벤트 토픽
        if KAFKA_TOPIC_USER_EVENTS not in admin_client.list_topics():
            topics_to_create.append(NewTopic(
                name=KAFKA_TOPIC_USER_EVENTS,
                num_partitions=2,
                replication_factor=1
            ))
        
        # 캔버스 이벤트 토픽
        if KAFKA_TOPIC_CANVAS not in admin_client.list_topics():
            topics_to_create.append(NewTopic(
                name=KAFKA_TOPIC_CANVAS,
                num_partitions=3,
                replication_factor=1
            ))
        
        # 채팅 메시지 처리 완료 응답 토픽
        if KAFKA_TOPIC_CHAT_REPLY not in admin_client.list_topics():
            topics_to_create.append(NewTopic(
                name=KAFKA_TOPIC_CHAT_REPLY,
                num_partitions=3,
                replication_factor=1
            ))
        
        # 캔버스 이벤트 처리 완료 응답 토픽
        KAFKA_TOPIC_CANVAS_REPLY = os.getenv('KAFKA_TOPIC_CANVAS_REPLY', 'canvas-events-reply')
        if KAFKA_TOPIC_CANVAS_REPLY not in admin_client.list_topics():
            topics_to_create.append(NewTopic(
                name=KAFKA_TOPIC_CANVAS_REPLY,
                num_partitions=3,
                replication_factor=1
            ))
        
        # 토픽 생성
        if topics_to_create:
            admin_client.create_topics(
                new_topics=topics_to_create,
                validate_only=False
            )
            # logger.info(f"✅ Kafka 토픽 생성 완료: {[topic.name for topic in topics_to_create]}")
        else:
            # logger.info("✅ 모든 Kafka 토픽이 이미 존재합니다.")
            pass
        
        admin_client.close()

        # Canvas Reply Consumer 시작 (MySQL 저장 후 실제 ID를 받아서 Redis 업데이트)
        try:
            from services.canvas_reply_consumer import get_canvas_reply_consumer
            canvas_reply_consumer = get_canvas_reply_consumer()
            canvas_reply_consumer.start()
            logger.info("✅ Canvas Reply Consumer 시작 완료")
        except Exception as consumer_error:
            logger.warning(f"⚠️ Canvas Reply Consumer 시작 실패: {consumer_error}")
            # Consumer 실패해도 서비스는 계속 실행
        
    except Exception as e:
        # logger.error(f"❌ Kafka 토픽 생성 실패: {e}")
        # 토픽 생성 실패해도 서비스는 계속 실행
        pass
    
    yield  # 애플리케이션 실행
    
    # 종료 시 리소스 정리
    logger.info("🛑 채팅 서비스 Producer 종료 중...")
    # 이미지 메시지는 직접 처리하므로 Kafka consumer 종료 처리 불필요
    
    # 태스크가 있다면 취소 (선택적)
    import asyncio
    tasks = [t for t in asyncio.all_tasks() if not t.done()]
    for task in tasks:
        if 'consumer' in task.get_name().lower() or 'media' in task.get_name().lower() or 'reply' in task.get_name().lower():
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
    
    # 잠시 대기하여 consumer가 정리될 시간 제공
    await asyncio.sleep(0.5)
    
    # Redis 연결 종료 (로컬 모듈 사용)
    try:
        from redis_service import close_redis
        await close_redis()
        logger.info("✅ Redis 연결 종료 완료")
    except Exception as e:
        logger.error(f"❌ Redis 종료 실패: {e}")
    
    from db.database import close_db
    await close_db()
    logger.info("✅ 채팅 서비스 Producer 종료 완료")
