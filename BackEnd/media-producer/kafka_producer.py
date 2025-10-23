from kafka import KafkaProducer
from fastapi import HTTPException
from .produce_schema import ProduceMessage
import json

# Constant Values Section
KAFKA_BROKER_URL = 'localhost:9092'    # broker address
KAFKA_TOPIC = 'fastapi-topic'            # topic name
PRODUCER_CLIENT_ID = 'fastapi_producer' # producer client id

# serializer
def serializer(message):
    return json.dumps(message).encode() # default utf-8

# connection
producer = KafkaProducer(
    bootstrap_servers=KAFKA_BROKER_URL,
    value_serializer=serializer,
    client_id=PRODUCER_CLIENT_ID
)

# produce kafka message
def produce_kafka_message(messageRequest : ProduceMessage):
    try:
        producer.send(KAFKA_TOPIC, json.dumps({'message':messageRequest.message}))
        producer.flush() # Ensures all messagges are sent
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))