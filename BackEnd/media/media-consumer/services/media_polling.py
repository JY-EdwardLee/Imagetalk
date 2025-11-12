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
        print("폴링을 시작합니다.")
        while not stop_event.is_set():
            records = consumer.poll(timeout_ms=5000, max_records=500) # timeout, max_records
            if not records:
                await asyncio.sleep(0.1)
                continue
            print("메시지가 있습니다. 처리를 시작합니다...")
            tasks = []
            for topic_partition, messages in records.items():
                for message in messages:
                    # process_message 함수 호출로 메시지 처리
                    print(f"Topic: {message.topic}, Partition: {message.partition}, Offset: {message.offset}")
                    print(f"Key: {message.key}, Value: {message.value}")
                    tasks.append(asyncio.create_task(process_message(message)))
            
            # 모든 메시지를 병렬로 처리하고 완료까지 대기
            if tasks:
                await asyncio.gather(*tasks, return_exceptions=True)
    except Exception as e:
        print(f"에러가 발생했습니다 : {e}")
    finally:
        print("컨슈머를를 종료합니다.")
        consumer.close()
