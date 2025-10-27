from kafka import KafkaProducer
from fastapi import HTTPException
from schema.message_schema import ProduceMessage
from services.media_serializer import media_producer_serializer
from core.config import config
import json

# connection
producer = KafkaProducer(
    bootstrap_servers=config.KAFKA_BROKER_URL,
    value_serializer=media_producer_serializer,
    client_id=config.PRODUCER_CLIENT_ID
)

# producer 메시지 생성
def produce_media_producer_message(produce_message : ProduceMessage):
    try:
        # Pydantic 모델을 dict로 변환
        message_dict = produce_message.model_dump(mode='json')
        # kafka 메시지 생성
        producer.send(config.KAFKA_TOPIC, json.dumps({'message': message_dict}))
        producer.flush() # Ensures all messages are sent
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
