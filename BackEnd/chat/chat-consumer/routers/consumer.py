"""
Consumer 관련 API 라우터
=======================

Consumer와 관련된 REST API 엔드포인트를 정의합니다.
"""

from fastapi import APIRouter, HTTPException
from services.kafka_consumer_service import get_chat_consumer, stop_chat_consumer
from pydantic import BaseModel
from typing import Dict, Any

router = APIRouter()

@router.get("/")
async def root():
    """
    Consumer 서비스 루트 엔드포인트
    
    Returns:
        dict: 서비스 정보
    """
    return {
        "service": "Chat Consumer Service",
        "status": "running",
        "port": 8002,
        "description": "Kafka 메시지 소비자 - 백그라운드 메시지 처리"
    }

@router.get("/health")
async def health_check():
    """
    헬스 체크 엔드포인트
    
    Returns:
        dict: 서비스 상태 정보
    """
    consumer = get_chat_consumer()
    stats = consumer.get_stats()
    
    return {
        "status": "healthy",
        "consumer_status": stats["status"],
        "kafka_broker": stats["kafka_broker"],
        "topics": stats["topics"],
        "stats": stats["stats"]
    }

@router.get("/stats")
async def get_consumer_stats():
    """
    Consumer 통계 조회
    
    Returns:
        dict: Consumer 통계 정보
    """
    consumer = get_chat_consumer()
    return consumer.get_stats()

@router.post("/restart")
async def restart_consumer():
    """
    Consumer 재시작
    
    Returns:
        dict: 재시작 결과
    """
    try:
        # Consumer 중지
        await stop_chat_consumer()
        
        # Consumer 재시작
        consumer = get_chat_consumer()
        import asyncio
        asyncio.create_task(consumer.start_consumer())
        
        return {
            "message": "Consumer가 재시작되었습니다.",
            "status": "success"
        }
    except Exception as e:
        # logger.error(f"❌ Consumer 재시작 실패: {e}")
        return {
            "message": f"Consumer 재시작 실패: {str(e)}",
            "status": "error"
        }

@router.post("/stop")
async def stop_consumer():
    """
    Consumer 중지
    
    Returns:
        dict: 중지 결과
    """
    try:
        await stop_chat_consumer()
        
        return {
            "message": "Consumer가 중지되었습니다.",
            "status": "success"
        }
    except Exception as e:
        # logger.error(f"❌ Consumer 중지 실패: {e}")
        return {
            "message": f"Consumer 중지 실패: {str(e)}",
            "status": "error"
        }

@router.get("/status")
async def get_consumer_status():
    """
    Consumer 상태 조회
    
    Returns:
        dict: Consumer 상태 정보
    """
    consumer = get_chat_consumer()
    stats = consumer.get_stats()
    
    return {
        "consumer_status": stats["status"],
        "is_running": stats["status"] == "running",
        "total_processed": stats["stats"]["total_processed"],
        "errors": stats["stats"]["errors"],
        "last_processed": stats["stats"]["last_processed"]
    }

