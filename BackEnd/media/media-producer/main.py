import logging
from fastapi import FastAPI, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from kafka.admin import NewTopic, KafkaAdminClient
from kafka.errors import TopicAlreadyExistsError
from services.media_producer import produce_media_producer_message
from services.kafka_singleton import kafka_producer_singleton
from contextlib import asynccontextmanager
from schema.message_schema import ProduceMessage
from core.config import config
from api.routes.message import router

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# lifespan
@asynccontextmanager
async def lifespan(app : FastAPI):
    # 앱 시작 시
    logger.info("=== Media Producer 서비스 시작 ===")
    
    # KafkaProducer 초기화 (싱글톤)
    try:
        kafka_producer_singleton.get_producer()
        logger.info("KafkaProducer 싱글톤 초기화 완료")
    except Exception as e:
        logger.error(f"KafkaProducer 초기화 실패: {e}")
        raise
    
    # creating topic
    admin_client = KafkaAdminClient(
        bootstrap_servers=config.KAFKA_BROKER_URL,
        client_id=config.KAFKA_ADMIN_CLIENT
    )
    try:
        admin_client.create_topics(                         # 새 topic 생성
            new_topics=[
                NewTopic(
                    name=config.KAFKA_TOPIC,
                    num_partitions=1,
                    replication_factor=1
                )
            ],
            validate_only=False
        )
        logger.info(f"Topic '{config.KAFKA_TOPIC}' created successfully")
    except TopicAlreadyExistsError:
        logger.info(f"Topic '{config.KAFKA_TOPIC}' already exists, skipping creation")
        # admin_client.delete_topics(topics=[KAFAKA_TOPIC]) # topic 삭제
    finally:
        admin_client.close()
    
    yield # separation point
    
    # 앱 종료 시
    logger.info("=== Media Producer 서비스 종료 ===")
    try:
        kafka_producer_singleton.close()
        logger.info("KafkaProducer 정상 종료 완료")
    except Exception as e:
        logger.error(f"KafkaProducer 종료 중 오류: {e}")

app = FastAPI(
    title="Media Producer",
    description="Media Producer API",
    version="1.0.0",
    docs_url="/api/media/docs",
    redoc_url="/api/media/redoc",
    openapi_url="/api/media/openapi.json",
    lifespan=lifespan
    )

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# health check
@app.get("/api/media/")
async def health_check():
    return {"status": "ok"}

# 라우터 등록
app.include_router(router, tags=["미디어 Producer Message 메시지 생성"])