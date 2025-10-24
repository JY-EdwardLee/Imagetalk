"""
채팅 관련 API 라우터
===================

채팅과 관련된 REST API 엔드포인트를 정의합니다.
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from services.websocket_service import WebSocketService
from services.kafka_service import get_kafka_service
from schemas.chat_schemas import Message

router = APIRouter()

@router.get("/")
async def root():
    """
    채팅 서비스 루트 엔드포인트
    
    Returns:
        dict: 서비스 정보
    """
    return {
        "service": "Chat Service (Project-based)",
        "status": "running",
        "port": 8001,
        "active_connections": 0,  # 실제로는 WebSocketService에서 가져와야 함
        "active_projects": 0,
        "kafka_topics": ["chat-messages", "user-events", "system-events"]
    }

@router.get("/health")
async def health_check():
    """
    헬스 체크 엔드포인트
    
    Returns:
        dict: 서비스 상태 정보
    """
    service = WebSocketService()
    return service.get_health_status()

@router.get("/test/kafka")
async def test_kafka_connection():
    """
    Kafka 연결 테스트
    
    Returns:
        dict: Kafka 연결 상태
    """
    try:
        kafka_service = get_kafka_service()
        return {
            "status": "success",
            "message": "Kafka 연결 성공",
            "broker_url": "localhost:9092"
        }
    except Exception as e:
        return {
            "status": "error",
            "message": f"Kafka 연결 실패: {str(e)}",
            "broker_url": "localhost:9092"
        }

@router.get("/test/kafka/stats")
async def get_kafka_stats():
    """
    Kafka 통계 조회 (Mock 모드에서만 사용)
    
    Returns:
        dict: Kafka 통계 정보
    """
    try:
        kafka_service = get_kafka_service()
        if hasattr(kafka_service, 'get_stats'):
            stats = kafka_service.get_stats()
            return {
                "status": "success",
                "message": "Kafka 통계 조회 성공",
                "stats": stats
            }
        else:
            return {
                "status": "info",
                "message": "실제 Kafka 서비스 사용 중 (통계 없음)",
                "service_type": "real_kafka"
            }
    except Exception as e:
        return {
            "status": "error",
            "message": f"통계 조회 실패: {str(e)}"
        }

@router.get("/projects")
async def get_projects():
    """
    활성 프로젝트(채팅방) 목록 조회
    
    Returns:
        dict: 프로젝트 목록
    """
    service = WebSocketService()
    return service.get_projects()

@router.get("/projects/{project_id}/users")
async def get_project_users(project_id: int):
    """
    특정 프로젝트(채팅방)의 사용자 목록 조회
    
    Args:
        project_id: 프로젝트 ID
        
    Returns:
        dict: 사용자 목록
    """
    service = WebSocketService()
    users = service.get_project_users(str(project_id))
    return {
        "project_id": project_id,
        "users": users,
        "user_count": len(users)
    }

@router.post("/send-message")
async def send_message_background(
    user_id: int,
    project_id: int,
    content: str,
    background_tasks: BackgroundTasks
):
    """
    백그라운드에서 메시지 전송 (테스트용)
    
    Args:
        user_id: 사용자 ID
        project_id: 프로젝트(채팅방) ID
        content: 메시지 내용
        background_tasks: 백그라운드 작업
        
    Returns:
        dict: 전송 결과
    """
    try:
        # Kafka Service를 사용하여 메시지 전송
        kafka_service = get_kafka_service()
        
        # 백그라운드에서 메시지 전송
        background_tasks.add_task(
            kafka_service.send_chat_message,
            str(user_id),
            str(project_id),
            content
        )
        
        return {
            "message": "메시지가 백그라운드에서 전송됩니다.",
            "status": "success",
            "user_id": user_id,
            "project_id": project_id,
            "content": content
        }
        
    except Exception as e:
        # logger.error(f"❌ 메시지 전송 실패: {e}")
        raise HTTPException(status_code=500, detail=f"메시지 전송 실패: {str(e)}")
