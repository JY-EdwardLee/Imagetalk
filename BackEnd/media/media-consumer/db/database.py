from typing import Any

from core.config import settings
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base
from dotenv import load_dotenv
import os

# .env 파일에서 환경변수 로드
load_dotenv()
MYSQL_USER = os.getenv("MYSQL_USER")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD")
MYSQL_SERVER = os.getenv("MYSQL_SERVER")
MYSQL_PORT = os.getenv("MYSQL_PORT")
MYSQL_DB = os.getenv("MYSQL_DB")

# 데이터베이스 URL 생성
print(f"DB_HOST: {settings.DB_HOST}")
print(f"Environment variables - MYSQL_USER: {MYSQL_USER}, MYSQL_SERVER: {MYSQL_SERVER}")

# 우선순위: settings > 환경변수
if settings.DB_HOST and settings.DB_USER and settings.DB_PASSWORD:
    # settings 값이 모두 있으면 settings 사용
    SQLALCHEMY_DATABASE_URL = f"mysql+aiomysql://{settings.DB_USER}:{settings.DB_PASSWORD}@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}"
    print(f"Using settings-based DB URL: mysql+aiomysql://{settings.DB_USER}:***@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}")
elif MYSQL_USER and MYSQL_PASSWORD and MYSQL_SERVER and MYSQL_PORT and MYSQL_DB:
    # 환경변수가 모두 있으면 환경변수 사용
    SQLALCHEMY_DATABASE_URL = f"mysql+aiomysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_SERVER}:{MYSQL_PORT}/{MYSQL_DB}"
    print(f"Using env-based DB URL: mysql+aiomysql://{MYSQL_USER}:***@{MYSQL_SERVER}:{MYSQL_PORT}/{MYSQL_DB}")
else:
    # 둘 다 불완전하면 에러
    raise ValueError(f"Database configuration incomplete. Settings: DB_HOST={settings.DB_HOST}, DB_USER={settings.DB_USER}. Env: MYSQL_USER={MYSQL_USER}, MYSQL_SERVER={MYSQL_SERVER}")

engine = create_async_engine(
    SQLALCHEMY_DATABASE_URL,
    echo=False,
    future=True,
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