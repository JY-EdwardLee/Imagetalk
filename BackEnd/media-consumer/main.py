from fastapi import FastAPI
import asyncio
from kafka import KafkaConsumer
import json

# Constants Section
KAFKA_BROKER_URL = 'localhost:9092'
KAFKA_TOPIC = 'fastapi-topic'
KAFKA_CONSUMER_ID = 'fastapi_consumer'

stop_polling_event = asyncio.Event()
app = FastAPI()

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
        KAFKA_TOPIC,
        bootstrap_servers=[KAFKA_BROKER_URL],
        auto_offset_reset='earliest', # 가장 앞서서부터 메시지를 가져온다.
        enable_auto_commit=True,
        group_id=KAFKA_CONSUMER_ID,
        value_deserializer=json_deserializer
    )
    return consumer

async def poll_consumer(consumer: KafkaConsumer):

    try:
        while not stop_polling_event.is_set():
            print("다시 폴링을 시도합니다")
            records = consumer.poll(5000, 500) # timeout, max_records
            if records:
                for record in records.values():
                    for message in record:
                        m = json.loads(message.value).get("message")
                        print(f"메시지 토픽 : {message.topic}, 메시지 키 : {message.key}, 메시지 값 : {m}")
            await asyncio.sleep(2)
    except Exception as e:
        print(f"에러가 발생했습니다 : {e}")
    finally:
        print("컨슈머를를 종료합니다.")
        consumer.close()

# endpoint
tasklist = []
@app.get("/trigger")
async def trigger_polling():

    if not tasklist:
        stop_polling_event.clear() # reset event
        consumer = create_kafka_consumer() # 컨슈머 생성
        task = asyncio.create_task(poll_consumer(consumer)) # 폴링
        tasklist.append(task) # tasklist에 추가
    
        return {"status": "폴링을 시작합니다."}
    return {"status": "폴링이 이미 실행 중입니다."}

@app.get("/stop-trigger")
async def stop_trigger():
    stop_polling_event.set()
    if tasklist:
        tasklist.pop()

    return {"status": "폴링을 종료합니다."}