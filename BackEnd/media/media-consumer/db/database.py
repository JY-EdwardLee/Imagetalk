from typing import Any

from core.config import settings
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base
from dotenv import load_dotenv
import os
import ssl

# .env 파일에서 환경변수 로드
load_dotenv()
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_SERVER = os.getenv("DB_SERVER")
DB_PORT = os.getenv("DB_PORT")
DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_SSL = os.getenv("DB_SSL", "")

# 데이터베이스 URL
if settings.DB_HOST == 'host.docker.internal':
    SQLALCHEMY_DATABASE_URL = f"mysql+aiomysql://root:!ssafy1304@host.docker.internal:3306/local"
    print(SQLALCHEMY_DATABASE_URL)
else:
    SQLALCHEMY_DATABASE_URL = f"mysql+aiomysql://{settings.DB_USER}:{settings.DB_PASSWORD}@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}"
    print(SQLALCHEMY_DATABASE_URL)

def get_ssl_context():
    if DB_SSL == "":
        return None

    ssl_ctx = ssl.create_default_context(cafile=DB_SSL)
    return ssl_ctx

ssl_ctx = get_ssl_context()

engine = create_async_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"ssl": ssl_ctx} if ssl_ctx else {},
    echo=True,  # SQL 로그 활성화
    future=True,
    pool_pre_ping=True,
    pool_recycle=3600,
    pool_size=2,
    max_overflow=2,
    )

async_session_factory = sessionmaker[Any](
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)

Base = declarative_base()

# DB 세션 가져오기
async def get_db() -> AsyncSession:
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()  # 성공 시 커밋
        except Exception:
            await session.rollback()  # 예외 시 롤백
            raise
        finally:
            await session.close()  # 세션 종료

# 데이터베이스 생성/삭제만 유지
"""
DB 최초초 생성 및 삭제
테이블 업데이트는 alembic을 사용 권장
"""
async def create_database():
    """데이터베이스 생성"""
    temp_engin = create_async_engine(
        SQLALCHEMY_DATABASE_URL,
        echo=False,
        future=True,
    )
    async with temp_engin.connect() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await temp_engin.dispose()

async def drop_database():
    """데이터베이스 삭제"""
    temp_engin = create_async_engine(
        SQLALCHEMY_DATABASE_URL,
        echo=False,
        future=True,
    )
    async with temp_engin.connect() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await temp_engin.dispose()

async def reset_database():
    """완전 초기화 후 Alembic으로 스키마 생성"""
    await drop_database()
    await create_database()
    print("Run 'alembic upgrade head' to create tables")