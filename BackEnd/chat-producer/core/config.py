"""
애플리케이션 설정
================

애플리케이션의 전반적인 설정을 정의합니다.
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from kafka.admin import NewTopic, KafkaAdminClient
from .kafka_config import (
    KAFKA_BROKER_URL, 
    KAFKA_TOPIC_CHAT, 
    KAFKA_TOPIC_USER_EVENTS, 
    KAFKA_TOPIC_SYSTEM_EVENTS,
    KAFKA_ADMIN_CLIENT_ID
)
import logging

logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    FastAPI 애플리케이션 생명주기 관리
    
    시작 시: Kafka 토픽 생성
    종료 시: 리소스 정리
    """
    # logger.info("🚀 채팅 서비스 Producer 시작 중...")
    
    try:
        # Kafka Admin Client 생성
        admin_client = KafkaAdminClient(
            bootstrap_servers=KAFKA_BROKER_URL,
            client_id=KAFKA_ADMIN_CLIENT_ID
        )
        
        # 필요한 토픽들 생성
        topics_to_create = []
        
        # 채팅 메시지 토픽
        if KAFKA_TOPIC_CHAT not in admin_client.list_topics():
            topics_to_create.append(NewTopic(
                name=KAFKA_TOPIC_CHAT,
                num_partitions=3,  # 3개 파티션으로 분산 처리
                replication_factor=1
            ))
        
        # 사용자 이벤트 토픽
        if KAFKA_TOPIC_USER_EVENTS not in admin_client.list_topics():
            topics_to_create.append(NewTopic(
                name=KAFKA_TOPIC_USER_EVENTS,
                num_partitions=2,
                replication_factor=1
            ))
        
        # 시스템 이벤트 토픽
        if KAFKA_TOPIC_SYSTEM_EVENTS not in admin_client.list_topics():
            topics_to_create.append(NewTopic(
                name=KAFKA_TOPIC_SYSTEM_EVENTS,
                num_partitions=1,
                replication_factor=1
            ))
        
        # 토픽 생성
        if topics_to_create:
            admin_client.create_topics(
                new_topics=topics_to_create,
                validate_only=False
            )
            # logger.info(f"✅ Kafka 토픽 생성 완료: {[topic.name for topic in topics_to_create]}")
        else:
            # logger.info("✅ 모든 Kafka 토픽이 이미 존재합니다.")
            pass
        
        admin_client.close()
        
    except Exception as e:
        # logger.error(f"❌ Kafka 토픽 생성 실패: {e}")
        # 토픽 생성 실패해도 서비스는 계속 실행
        pass
    
    yield  # 애플리케이션 실행
    
    # 종료 시 리소스 정리
    # logger.info("🛑 채팅 서비스 Producer 종료 중...")
    # close_chat_producer()
    # logger.info("✅ 채팅 서비스 Producer 종료 완료")
