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
            '/var/jenkins_home/workspace/.env',  # Jenkins workspace
            os.getenv('LOCAL_ENV_FILE', '.env'),  # Jenkins에서 제공하는 경로
        ],
        env_file_encoding='utf-8',
        case_sensitive=True,
        # 환경변수 우선순위: 시스템 환경변수 > .env 파일
        env_prefix='',
    )
    # Constants Section
    KAFKA_BROKER_URL: str = 'kafka:9092'
    KAFKA_TOPIC: str = 'media-producer-topic'
    PRODUCER_CLIENT_ID: str = 'media-consumer-producer-client'
    CONSUMER_GROUP_ID: str = 'media-consumer-group'
    KAFKA_ADMIN_CLIENT: str = 'media-consumer-admin-client'

    DB_LOCAL : str = 'local'
    DB_HOST: str = 'host.docker.internal'
    DB_PORT: str = '3306'
    DB_USER: str = 'root'
    DB_PASSWORD: str = '!ssafy1304'
    DB_NAME: str = 'local'

settings = Settings()
