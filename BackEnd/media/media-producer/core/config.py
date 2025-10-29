from pydantic_settings import BaseSettings
from pydantic_settings import SettingsConfigDict

# Config 클래스 정의
class Config(BaseSettings):
    # 환경변수 주입
    model_config = SettingsConfigDict(
        env_file='.env',
        env_file_encoding='utf-8',
        case_sensitive=True,
    )

    KAFKA_BROKER_URL: str ='infra_kafka:9092'
    KAFKA_TOPIC: str = 'media-producer-topic'
    PRODUCER_CLIENT_ID: str = 'media-producer-producer-client'
    KAFKA_ADMIN_CLIENT: str = 'media-producer-admin-client'

config = Config()