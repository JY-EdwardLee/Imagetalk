#!/usr/bin/env python3
"""
Kafka Consumer Script
독립적으로 실행되는 Kafka 메시지 소비자
"""

import json
import signal
import sysconfig
import asyncio
import sys
from core.config import settings
from services.media_service import process_message
from services.media_polling import create_kafka_consumer, poll_consumer

# 전역 변수로 consumer 관리
consumer = None
running = True
task_list = []

# constants
KAFKA_BROKER_URL: str = settings.KAFKA_BROKER_URL
KAFKA_TOPIC: str = settings.KAFKA_TOPIC
PRODUCER_CLIENT_ID: str = settings.PRODUCER_CLIENT_ID
KAFKA_ADMIN_CLIENT: str = settings.KAFKA_ADMIN_CLIENT

def signal_handler(signum, frame):
    """Graceful shutdown handler"""
    global running, consumer
    print(f"\n신호 {signum} 수신. 컨슈머를 종료합니다...")
    running = False
    if consumer:
        consumer.close()
    sys.exit(0)


async def main():
    """메인 실행 함수"""
    global consumer, running, task_list
    
    # 시그널 핸들러 등록
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    print("Kafka Consumer 시작...")
    print(f"토픽: {KAFKA_TOPIC}")
    print(f"브로커: {KAFKA_BROKER_URL}")
    
    try:
        consumer = create_kafka_consumer()
        task = asyncio.create_task(poll_consumer(consumer))
        task_list.append(task)
        
        await task
                
    except Exception as e:
        print(f"Consumer 실행 중 오류: {e}")
    finally:
        if consumer:
            print("Consumer 연결을 종료합니다.")
            consumer.close()

if __name__ == "__main__":
    asyncio.run(main())