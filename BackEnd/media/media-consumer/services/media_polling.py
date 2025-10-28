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
    consumer = KafkaConsumer(
        settings.KAFKA_TOPIC,
        bootstrap_servers=[settings.KAFKA_BROKER_URL],
        auto_offset_reset='earliest', # 가장 앞에서부터 메시지를 가져온다.
        enable_auto_commit=True,
        group_id=settings.PRODUCER_CLIENT_ID,  # Using PRODUCER_CLIENT_ID as consumer group
        value_deserializer=json_deserializer
    )
    return consumer

async def poll_consumer(consumer: KafkaConsumer, stop_event: asyncio.Event = None):
    if stop_event is None:
        stop_event = asyncio.Event()
    
    try:
        while not stop_event.is_set():
            print("다시 폴링을 시도합니다")
            records = consumer.poll(5000, 500) # timeout, max_records
            if records:
                for record in records.values():
                    for message in record:
                        # process_message 함수 호출로 메시지 처리
                        print("Consuming.....")
                        print("%s:%d:%d: key=%s value=%s" % (message.topic, message.partition,
                                         message.offset, message.key, message.value))
                        process_message(message)
            await asyncio.sleep(2)
    except Exception as e:
        print(f"에러가 발생했습니다 : {e}")
    finally:
        print("컨슈머를를 종료합니다.")
        consumer.close()
