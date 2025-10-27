"""
데이터베이스 연결 및 세션 관리
==============================

SQLAlchemy를 사용한 MySQL 데이터베이스 연결 및 세션 관리를 mobile합니다.
"""

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy import MetaData
from core.config import DATABASE_URL
import logging

logger = logging.getLogger(__name__)

# 비동기 엔진 생성
engine = create_async_engine(
    DATABASE_URL,
    echo=False,  # SQL 쿼리 로깅 (개발 시 True)
    future=True,
    pool_pre_ping=True,  # 연결 상태 확인
    pool_recycle=3600,  # 1시간마다 연결 재생성
)

# 비동기 세션 팩토리 생성
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

# Base 클래스 생성 (모델들이 상속받을 클래스)
Base = declarative_base()


async def get_db() -> AsyncSession:
    """
    데이터베이스 세션을 가져오는 의존성 함수
    
    FastAPI의 Depends를 통해 사용됩니다.
    
    Yields:
        AsyncSession: 비동기 데이터베이스 세션
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db():
    """
    데이터베이스 초기화
    
    MySQL에서 테이블이 이미 생성되어 있으므로 모델만 import합니다.
    """
    try:
        # 모델들을 import하여 Base.metadata에 등록 (테이블 자동 생성은 하지 않음)
        from models import (
            ChatRoom, ChatMessage,  # 채팅
            User, UserToken, Friend,  # 사용자
            Project, ProjectMember, ProjectInvite,  # 프로젝트
            Message, MessageMention,  # 메시지
            # 캔버스
            MediaFile, CanvasRoom, CanvasLayer, 
            CanvasLayerObject, CanvasLayerComment, CanvasCommentThread
        )
        
        logger.info("✅ 데이터베이스 모델 로드 완료")
    except Exception as e:
        logger.error(f"❌ 데이터베이스 모델 로드 실패: {e}")
        # 모델 로드 실패는 치명적이지 않을 수 있으므로 raise하지 않음
        pass


async def close_db():
    """
    데이터베이스 연결 종료
    """
    try:
        await engine.dispose()
        logger.info("✅ 데이터베이스 연결 종료 완료")
    except Exception as e:
        logger.error(f"❌ 데이터베이스 연결 종료 실패: {e}")


