from kafka import KafkaConsumer
from json import loads
from asyncio import Event
import json
import asyncio
from core.config import settings
from services.media_service import process_message

# serializer
def json_deserializer(message):
    if message is None:
        return
    try:
        return json.loads(message.decode('utf-8'))
    except:
        print("디코딩에 실패했습니다.")
        return None

def create_kafka_consumer():
    print(f"Creating Kafka Consumer:")
    print(f"  Topic: {settings.KAFKA_TOPIC}")
    print(f"  Broker: {settings.KAFKA_BROKER_URL}")
    print(f"  Group ID: {settings.CONSUMER_GROUP_ID}")
    
    consumer = KafkaConsumer(
        settings.KAFKA_TOPIC,
        bootstrap_servers=[settings.KAFKA_BROKER_URL],
        auto_offset_reset='earliest', # 가장 앞에서부터 메시지를 가져온다.
        enable_auto_commit=True,
        group_id=settings.CONSUMER_GROUP_ID,  # Using proper consumer group ID
        value_deserializer=json_deserializer
    )
    print("Kafka Consumer created successfully")
    return consumer

async def poll_consumer(consumer: KafkaConsumer, stop_event: asyncio.Event = None):
    if stop_event is None:
        stop_event = asyncio.Event()
    
    try:
        while not stop_event.is_set():
            print("다시 폴링을 시도합니다...")
            records = consumer.poll(timeout_ms=5000, max_records=500) # timeout, max_records
            if records:
                print(f"Received {len(records)} record batches")
                for topic_partition, messages in records.items():
                    print(f"Processing {len(messages)} messages from {topic_partition}")
                    for message in messages:
                        # process_message 함수 호출로 메시지 처리
                        print("Consuming message...")
                        print(f"Topic: {message.topic}, Partition: {message.partition}, Offset: {message.offset}")
                        print(f"Key: {message.key}, Value: {message.value}")
                        await process_message(message)
            else:
                print("No messages received, continuing to poll...")
            await asyncio.sleep(1)
    except Exception as e:
        print(f"에러가 발생했습니다 : {e}")
    finally:
        print("컨슈머를를 종료합니다.")
        consumer.close()
