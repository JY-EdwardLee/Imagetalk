from fastapi import FastAPI, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from kafka.admin import NewTopic, KafkaAdminClient
from services.media_producer import produce_media_producer_message
from contextlib import asynccontextmanager
from schema.message_schema import ProduceMessage
from core.config import config
from api.routes.message import router

# lifespan
@asynccontextmanager
async def lifespan(app : FastAPI):
    # creating topic
    admin_client = KafkaAdminClient(
        bootstrap_servers=config.KAFKA_BROKER_URL,
        client_id=config.KAFKA_ADMIN_CLIENT
    )
    if not config.KAFKA_TOPIC in admin_client.list_topics():       # topic이 없을 때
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
        # admin_client.delete_topics(topics=[KAFAKA_TOPIC]) # topic 삭제
    yield # seperation point

app = FastAPI(lifespan=lifespan)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# health check
@app.get("/")
async def health_check():
    return {"status": "ok"}

# 라우터 등록
app.include_router(router, tags=["미디어 Producer Message 메시지 생성"])