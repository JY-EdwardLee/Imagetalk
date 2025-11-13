import logging
from pydantic_settings import BaseSettings
from pydantic_settings import SettingsConfigDict
import os

# Config 클래스 정의
class Config(BaseSettings):
    # 환경변수 주입
    model_config = SettingsConfigDict(
        env_file='.env',
        env_file_encoding='utf-8',
        case_sensitive=True,
        extra="ignore"
    )

    KAFKA_BROKER_URL: str ='3.34.94.22:9092'
    KAFKA_TOPIC: str = 'schedule-producer-topic'
    PRODUCER_CLIENT_ID: str = 'schedule-producer-producer-client'
    KAFKA_ADMIN_CLIENT: str = 'schedule-producer-admin-client'
    
    DB_HOST: str = 'host.docker.internal'
    DB_PORT: int = 3306
    DB_NAME: str = 'local'
    DB_USER: str = 'root'
    DB_PASSWORD: str = '!ssafy1304'
    DB_SSL: str | None = None


    def log_config_values(self):
        """설정 값들을 로그로 출력"""
        logger = logging.getLogger(__name__)
        logger.info("=== Schedule Producer Configuration ===")
        logger.info(f"KAFKA_BROKER_URL: {self.KAFKA_BROKER_URL}")
        logger.info(f"KAFKA_TOPIC: {self.KAFKA_TOPIC}")
        logger.info(f"PRODUCER_CLIENT_ID: {self.PRODUCER_CLIENT_ID}")
        logger.info(f"KAFKA_ADMIN_CLIENT: {self.KAFKA_ADMIN_CLIENT}")
        logger.info("======================================")

config = Config()

# 서비스 시작 시 설정 값 로그 출력
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
config.log_config_values()