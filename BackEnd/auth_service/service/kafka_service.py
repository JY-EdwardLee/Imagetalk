# auth_service/kafka_producer.py

from aiokafka import AIOKafkaProducer
import json
from typing import Optional
from config import settings

producer: Optional[AIOKafkaProducer] = None

async def get_kafka_producer() -> AIOKafkaProducer:
    global producer
    if producer is None:
        producer = AIOKafkaProducer(
            bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
            value_serializer=lambda v: json.dumps(v).encode('utf-8')
        )
        await producer.start()
    return producer

async def send_kafka_message(topic: str, message: dict):
    kafka = await get_kafka_producer()
    await kafka.send_and_wait(topic, message)
