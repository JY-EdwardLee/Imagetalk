from pydantic_settings import BaseSettings
from pydantic_settings import SettingsConfigDict
import os
import sys

# Config 클래스 정의
class Settings(BaseSettings):
    # 환경변수 주입
    model_config = SettingsConfigDict(
        # 여러 .env 파일 경로 시도 (Jenkins credentials 포함)
        env_file=[
            '.env',  # 기본 경로
        ],
        env_file_encoding='utf-8',
        case_sensitive=True,
        # 환경변수 우선순위: 시스템 환경변수 > .env 파일
        env_prefix='',
        extra="ignore"
    )
    # Constants Section
    KAFKA_BROKER_URL: str = '3.34.94.22:9092'
    KAFKA_TOPIC: str = 'schedule-producer-topic'
    KAFKA_TOPIC_USER_EVENT: str = 'user-events-topic'
    PRODUCER_CLIENT_ID: str = 'schedule-consumer-producer-client'
    CONSUMER_GROUP_ID: str = 'schedule-consumer-group'
    KAFKA_ADMIN_CLIENT: str = 'schedule-consumer-admin-client'

    DB_HOST: str = 'host.docker.internal'
    DB_PORT: str = '3306'
    DB_USER: str = 'root'
    DB_PASSWORD: str = '!ssafy1304'
    DB_NAME: str = 'local'
    DB_SSL: str | None = ""

settings = Settings()
