"""
Kafka 설정
==========

Kafka 관련 모든 설정을 정의합니다.
"""

# Kafka 브로커 설정
KAFKA_BROKER_URL = 'localhost:9092'

# Kafka 토픽 설정
KAFKA_TOPIC_CHAT = 'chat-messages'
KAFKA_TOPIC_USER_EVENTS = 'user-events'
KAFKA_TOPIC_SYSTEM_EVENTS = 'system-events'

# Kafka Consumer 설정
KAFKA_CONSUMER_GROUP_ID = 'chat_consumer_group'
KAFKA_CONSUMER_CLIENT_ID = 'chat_consumer'
KAFKA_CONSUMER_AUTO_OFFSET_RESET = 'earliest'
KAFKA_CONSUMER_ENABLE_AUTO_COMMIT = True
KAFKA_CONSUMER_SESSION_TIMEOUT_MS = 30000
KAFKA_CONSUMER_HEARTBEAT_INTERVAL_MS = 10000
