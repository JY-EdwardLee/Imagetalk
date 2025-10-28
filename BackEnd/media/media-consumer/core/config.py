from pydantic_settings import BaseSettings
from pydantic_settings import SettingsConfigDict

# Config 클래스 정의
class settings(BaseSettings):
    # 환경변수 주입
    model_config = SettingsConfigDict(
        env_file='.env',
        env_file_encoding='utf-8',
        case_sensitive=True,
    )
    # Constants Section
    KAFKA_BROKER_URL: str = 'kafka:9092'
    KAFKA_TOPIC: str = 'media-topic'
    PRODUCER_CLIENT_ID: str = 'media-consumer-client'
    KAFKA_ADMIN_CLIENT: str = 'media-consumer-admin-client'

    DB_HOST: str = 'localhost'
    DB_PORT: int = 3306
    DB_USER: str = 'root'
    DB_PASSWORD: str = '!ssafy1304'
    DB_NAME: str = 'local'

settings = settings()