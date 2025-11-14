from kafka import KafkaConsumer
from json import loads
from asyncio import Event
import json
import asyncio
from core.config import settings
from services.schedule_service import process_message
from services.schedule_user_service import process_user_event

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
    print(f"  Topic: {settings.KAFKA_TOPIC}, {settings.KAFKA_TOPIC_USER_EVENT}")
    print(f"  Broker: {settings.KAFKA_BROKER_URL}")
    print(f"  Group ID: {settings.CONSUMER_GROUP_ID}")
    
    consumer = KafkaConsumer(
        settings.KAFKA_TOPIC,
        settings.KAFKA_TOPIC_USER_EVENT,
        bootstrap_servers=[settings.KAFKA_BROKER_URL],
        auto_offset_reset='earliest', # 가장 앞에서부터 메시지를 가져온다.
        enable_auto_commit=False,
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
            for topic_partition, messages in records.items():
                for message in messages:
                    # process_message 함수 호출로 메시지 처리
                    print(f"Topic: {message.topic}, Partition: {message.partition}, Offset: {message.offset}")
                    print(f"Key: {message.key}, Value: {message.value}")

                    try:
                        if message.topic == settings.KAFKA_TOPIC:
                            await process_message(message)
                        elif message.topic == settings.KAFKA_TOPIC_USER_EVENT:
                            await process_user_event(message.value)

                        # 처리 성공 시에만 오프셋 커밋
                        consumer.commit()
                    except Exception as msg_err:
                        # 에러를 로깅하고, 커밋하지 않아 동일 메시지가 다시 시도되도록 함
                        print(f"메시지 처리 중 오류 발생 (topic={message.topic}, offset={message.offset}): {msg_err}")
                        continue
                    
    except Exception as e:
        print(f"에러가 발생했습니다 : {e}")
    finally:
        print("컨슈머를를 종료합니다.")
        consumer.close()
