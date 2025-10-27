from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base

from core.config import settings

# 데이터베이스 URL
SQLALCHEMY_DATABASE_URL = settings.DATABASE_URL

engine = create_async_engine(
    SQLALCHEMY_DATABASE_URL,
    echo=settings.ECHO,
    future=True,
    )

async_session_factory = sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
    bind=engine,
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
        echo=settings.ECHO,
        future=True,
    )
    async with temp_engin.connect() as conn:
        await conn.run_sync(Base.metadata.create_all)

async def drop_database():
    """데이터베이스 삭제"""
    temp_engin = create_async_engine(
        SQLALCHEMY_DATABASE_URL,
        echo=settings.ECHO,
        future=True,
    )
    async with temp_engin.connect() as conn:
        await conn.run_sync(Base.metadata.drop_all)

async def reset_database():
    """완전 초기화 후 Alembic으로 스키마 생성"""
    await drop_database()
    await create_database()
    print("Run 'alembic upgrade head' to create tables")