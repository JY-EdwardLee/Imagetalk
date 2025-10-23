from fastapi import FastAPI, BackgroundTasks
from kafka.admin import NewTopic, KafkaAdminClient
from .kafka_producer import produce_kafka_message
from contextlib import asynccontextmanager
from .produce_schema import ProduceMessage

# Constants Section
KAFKA_BROKER_URL = 'localhost:9092'
KAFKA_TOPIC = 'fastapi-topic'
KAFKA_ADMIN_CLIENT = 'fastapi-admin-client' # 인스턴트 생성하는 ID

@asynccontextmanager
async def lifespan(app : FastAPI):
    # creating topic
    admin_client = KafkaAdminClient(
        bootstrap_servers=KAFKA_BROKER_URL,
        client_id=KAFKA_ADMIN_CLIENT
    )
    if not KAFKA_TOPIC in admin_client.list_topics():  # topic이 없을 때
        admin_client.create_topics(                     # 새 topic 생성
            new_topics=[
                NewTopic(
                    name=KAFKA_TOPIC,
                    num_partitions=1,
                    replication_factor=1
                )
            ],
            validate_only=False
        )
        # admin_client.delete_topics(topics=[KAFAKA_TOPIC]) # topic 삭제
    yield # seperation point

app = FastAPI(lifespan=lifespan)

# endpoint
@app.post("/produce/messgae/", tags={"Produce Messgae"})
async def produce_message(messageRequest : ProduceMessage, background_tasks : BackgroundTasks):
    background_tasks.add_task(produce_kafka_message, messageRequest)
    return {"message": "메시지가 도착했습니다."}