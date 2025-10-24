"""
채팅 관련 API 라우터
===================

채팅과 관련된 REST API 엔드포인트를 정의합니다.
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from ..services.connection_service import ConnectionService
from ..services.kafka_service import get_kafka_service
from ..schemas.chat_schemas import Message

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
        "active_connections": 0,  # 실제로는 ConnectionService에서 가져와야 함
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
    service = ConnectionService()
    return service.get_health_status()

@router.get("/projects")
async def get_projects():
    """
    활성 프로젝트(채팅방) 목록 조회
    
    Returns:
        dict: 프로젝트 목록
    """
    service = ConnectionService()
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
    service = ConnectionService()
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
