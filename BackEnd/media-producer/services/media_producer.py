from kafka import KafkaProducer
from fastapi import HTTPException
from schema.message_schema import ProduceMessage
from services.media_serializer import media_producer_serializer
from core.config import config
import json
from datetime import datetime

# connection
producer = KafkaProducer(
    bootstrap_servers=config.KAFKA_BROKER_URL,
    value_serializer=media_producer_serializer,
    client_id=config.PRODUCER_CLIENT_ID
)

# produce media producer message
def produce_media_producer_message(messageRequest : ProduceMessage):
    try:
        producer.send(config.KAFKA_TOPIC, json.dumps({'message':messageRequest.message}))
        producer.flush() # Ensures all messagges are sent
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))