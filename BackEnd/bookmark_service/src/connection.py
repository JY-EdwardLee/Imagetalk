from sqlalchemy.ext.asyncio import async_sessionmaker, AsyncSession, create_async_engine
from config import DB_HOST, DB_NAME, DB_USER, DB_PASSWORD, DB_PORT, DB_SSL

DATABASE_URL = f"mysql+asyncmy://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}{DB_SSL}"
engine = create_async_engine(
    DATABASE_URL,
    pool_size=1,
    max_overflow=1,
    pool_recycle=1800,
    pool_timeout=30,
)

                 # 비동기 전용 생성기, 비동기 엔진,  세션에서 commit이 일어난 뒤 모든 ORM 객체의 데이터가 무효화, 어떤 세션 클래스를 사용할지 지정
                 # autocommit=False가 기본값으로 설정되어 있음
SessionFactory = async_sessionmaker(bind=engine, expire_on_commit=False, class_=AsyncSession)


async def get_db() -> AsyncSession:
    # async with 블록이 자동으로 session.close()를 호출해주기 때문에 session.close()는 필요 없음. java에도 비슷한 게 있음.
    async with SessionFactory() as session:
        yield session
