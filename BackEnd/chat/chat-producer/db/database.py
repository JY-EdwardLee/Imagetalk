"""
Chat 공유 데이터베이스 설정
============================

공유 데이터베이스 연결 및 세션 관리
"""

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy import text
from dotenv import load_dotenv
from pathlib import Path
import os
import logging
import ssl

logger = logging.getLogger(__name__)

# .env 파일에서 환경변수 로드 (서비스 루트 고정)
load_dotenv(Path(__file__).parent.parent / ".env")

# 환경 변수 설정
DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_NAME = os.getenv("DB_NAME")
DB_CHARSET = os.getenv("DB_CHARSET", "utf8mb4")
DB_SSL = os.getenv("DB_SSL", "")

# 데이터베이스 URL
SQLALCHEMY_DATABASE_URL = f"mysql+aiomysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}?charset={DB_CHARSET}"


def get_ssl_context():
    if DB_SSL == "":
        return None

    ssl_ctx = ssl.create_default_context(cafile=DB_SSL)
    return ssl_ctx

ssl_ctx = get_ssl_context()

# 비동기 엔진 생성
engine = create_async_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"ssl": ssl_ctx} if ssl_ctx else {},
    echo=False,
    future=True,
    pool_pre_ping=True,
    pool_recycle=3600,
    pool_size=2,
    max_overflow=1,
)

# 비동기 세션 팩토리 생성
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.asyncio import AsyncSession

AsyncSessionLocal = sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

# Base 클래스 생성
Base = declarative_base()

# DB 세션 가져오기
async def get_db():
    """
    데이터베이스 세션을 가져오는 의존성 함수
    
    FastAPI의 Depends를 통해 사용됩니다.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()  # 성공 시 커밋
        except Exception:
            await session.rollback()  # 예외 시 롤백
            raise
        finally:
            await session.close()  # 세션 종료

async def init_db():
    """
    데이터베이스 초기화
    MySQL에서 테이블이 이미 생성되어 있으므로 모델만 import합니다.
    """
    try:
        # MySQL 연결 테스트
        logger.info(f"🔗 MySQL 연결 시도: {DB_HOST}:{DB_PORT}/{DB_NAME}")
        
        # 연결 테스트
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
            logger.info(f"✅ MySQL 연결 성공: {DB_HOST}:{DB_PORT}/{DB_NAME}")
        
        # 모델들을 import하여 Base.metadata에 등록
        from models import (
            # User
            User, UserToken, Friend,
            # Project
            Project, ProjectMember, ProjectInvite,
            # Message
            Message, MessageMention,
            # Canvas
            MediaFile, CanvasRoom, CanvasLayer,
            CanvasLayerObject, CanvasLayerComment, CanvasCommentThread,
            # ObjectType
            ObjectType,
            # Schedule
            Schedule,
            # Notification
            Notification
        )
        
        logger.info("✅ 데이터베이스 모델 로드 완료")
    except Exception as e:
        logger.error(f"❌ 데이터베이스 연결 실패: {e}")
        logger.error(f"❌ 연결 정보: {DB_HOST}:{DB_PORT}/{DB_NAME}")

async def close_db():
    """
    데이터베이스 연결 종료
    """
    if engine:
        await engine.dispose()
        logger.info("✅ 데이터베이스 연결 종료 완료")

