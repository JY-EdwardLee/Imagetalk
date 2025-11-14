import logging

from aiokafka import AIOKafkaConsumer
import json
from config import KAFKA_BOOTSTRAP_SERVERS, TOPIC_NAME
from service.user import delete_bookmarks_by_user_id

async def consume_messages():
    consumer = AIOKafkaConsumer(
        TOPIC_NAME,
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
        value_deserializer=lambda v: json.loads(v.decode('utf-8')),
        group_id="bookmark-service-consumer-group"
    )
    await consumer.start()
    try:
        async for msg in consumer:
            logging.info(msg)
            data = msg.value
            if data.get("event") == "user_deleted":
                await delete_bookmarks_by_user_id(int(data.get("user_id")))

    finally:
        await consumer.stop()