from pydantic_settings import BaseSettings
from typing import List, Optional
import os
from pathlib import Path


class Settings(BaseSettings):
    """애플리케이션 설정"""
    
    # 서버 설정
    HOST: str
    PORT: int
    DEBUG: bool
    
    # CORS 설정
    ALLOWED_ORIGINS: List[str]
    
    # 데이터베이스 설정
    DB_HOST: str
    DB_PORT: int
    DB_USER: str
    DB_PASSWORD: str
    DB_NAME: str
    DB_SSL: str | None = ""
    
    @property
    def DATABASE_URL(self) -> str:
        return f"mysql+pymysql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}{self.DB_SSL}"
    
    # JWT 설정
    SECRET_KEY: str
    ALGORITHM: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int
    
    # 소셜 로그인 설정 (Google)
    GOOGLE_CLIENT_ID: str
    GOOGLE_CLIENT_SECRET: str
    GOOGLE_REDIRECT_URI: str
    
    # 소셜 로그인 설정 (Kakao)
    KAKAO_CLIENT_ID: str
    KAKAO_CLIENT_SECRET: str
    KAKAO_REDIRECT_URI: str
    
    # 소셜 로그인 설정 (Naver)
    NAVER_CLIENT_ID: str
    NAVER_CLIENT_SECRET: str
    NAVER_REDIRECT_URI: str

    # 테스트용 이메일 로그인 쿠키 설정
    EMAIL_LOGIN_COOKIE_SAMESITE: str = "none"
    EMAIL_LOGIN_COOKIE_SECURE: Optional[bool] = True

    # 아바타/프로필 이미지 업로드 설정
    # 컨테이너 내부 저장 경로 (영속 볼륨 마운트 대상)
    AVATAR_DIR: str = "/app/storage/avatars"
    # 정적 파일 접근 베이스 URL (FastAPI StaticFiles 마운트 경로와 일치)
    AVATAR_BASE_URL: str = "http://localhost:8000/api/auth/static/avatars"
    # 허용 확장자 및 최대 업로드 크기(MB)
    ALLOWED_IMAGE_EXT: List[str] = ["png", "jpg", "webp"]
    MAX_UPLOAD_SIZE_MB: int = 5
    
    # Chat Producer URL (알림 전송용)
    CHAT_PRODUCER_URL: Optional[str] = None

    # Kafka
    KAFKA_BOOTSTRAP_SERVERS: str = "infra_kafka:9092"
    
    class Config:
        # 여러 위치에서 .env 파일을 찾도록 설정 (Jenkins CI/CD 호환)
        env_file = [
            Path(__file__).parent / ".env",  # auth_service/.env (로컬 개발)
            Path(__file__).parent.parent / ".env",  # BackEnd/.env (Jenkins)
            ".env",  # 현재 작업 디렉토리 (fallback)
        ]
        env_file_encoding = "utf-8"
        case_sensitive = True
        # 환경변수가 .env 파일보다 우선순위를 가지도록 설정
        env_prefix = ""  # 접두사 없이 직접 환경변수 사용
        extra="ignore"


settings = Settings()