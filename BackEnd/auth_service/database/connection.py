"""
데이터베이스 연결 설정
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from auth_service.config import settings

# 데이터베이스 엔진 생성
engine = create_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,  # 개발 모드에서 SQL 쿼리 로깅
    pool_pre_ping=True,   # 연결 상태 확인
    pool_size=10,         # 커넥션 풀 크기
    max_overflow=20       # 최대 추가 연결 수
)

# 세션 팩토리
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()