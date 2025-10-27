"""
채팅 관련 API 라우터
===================

채팅과 관련된 REST API 엔드포인트를 정의합니다.
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from core.database import get_db
from models.message import Message as MessageModel
from models.user import User
from models.project import ProjectMember, MemberRole
from services.websocket_service import WebSocketService
from services.kafka_service import get_kafka_service
from schemas.chat_schemas import Message
from typing import List, Optional
import logging

logger = logging.getLogger(__name__)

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
        logger.error(f"❌ 메시지 전송 실패: {e}")
        raise HTTPException(status_code=500, detail=f"메시지 전송 실패: {str(e)}")


@router.get("/projects/{project_id}/messages")
async def get_project_messages(
    project_id: int,
    limit: int = Query(default=50, ge=1, le=100, description="조회할 메시지 수"),
    offset: int = Query(default=0, ge=0, description="시작 위치"),
    db: AsyncSession = Depends(get_db)
):
    """
    특정 프로젝트의 채팅 메시지 목록 조회 (페이지네이션)
    
    Args:
        project_id: 프로젝트 ID
        limit: 조회할 메시지 수 (기본값: 50, 최대: 100)
        offset: 시작 위치 (기본값: 0)
        db: 데이터베이스 세션
        
    Returns:
        dict: 메시지 목록 및 페이징 정보
    """
    try:
        # 메시지 조회 (최신순 정렬)
        query = select(MessageModel).where(
            MessageModel.project_id == project_id,
            MessageModel.is_deleted == False
        ).order_by(desc(MessageModel.created_at)).limit(limit).offset(offset)
        
        result = await db.execute(query)
        messages = result.scalars().all()
        
        # MediaFile 모델 import
        from models.canvas import MediaFile
        
        # 메시지 데이터 포맷
        message_list = []
        for msg in messages:
            message_data = {
                "message_id": msg.message_id,
                "sender_id": msg.sender_id,
                "content": msg.content,
                "message_type": msg.message_type.value if msg.message_type else "TEXT",
                "is_updated": msg.is_updated,
                "created_at": msg.created_at.isoformat() if msg.created_at else None,
                "updated_at": msg.updated_at.isoformat() if msg.updated_at else None
            }
            
            # 이미지 메시지인 경우 media_files 정보도 조회
            if msg.message_type and msg.message_type.value == "IMAGE":
                media_query = select(MediaFile).where(MediaFile.message_id == msg.message_id)
                media_result = await db.execute(media_query)
                media = media_result.scalar_one_or_none()
                
                if media:
                    message_data["media"] = {
                        "media_id": media.media_id,
                        "file_name": media.file_name,
                        "file_url": media.file_url,
                        "version": media.version
                    }
            
            message_list.append(message_data)
        
        return {
            "status": "success",
            "project_id": project_id,
            "messages": message_list,
            "count": len(message_list),
            "limit": limit,
            "offset": offset
        }
        
    except Exception as e:
        logger.error(f"❌ 메시지 조회 실패: {e}")
        raise HTTPException(status_code=500, detail=f"메시지 조회 실패: {str(e)}")


@router.get("/projects/{project_id}/members")
async def get_project_members(
    project_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    프로젝트(채팅방)의 모든 멤버 목록 조회
    
    Args:
        project_id: 프로젝트 ID
        db: 데이터베이스 세션
        
    Returns:
        dict: 멤버 목록 (DB에 등록된 모든 멤버)
    """
    try:
        # 프로젝트 멤버 조회
        query = select(ProjectMember).where(ProjectMember.project_id == project_id)
        result = await db.execute(query)
        members = result.scalars().all()
        
        # 사용자 정보도 함께 조회
        member_list = []
        for member in members:
            # 사용자 정보 조회
            user_query = select(User).where(User.user_id == member.user_id)
            user_result = await db.execute(user_query)
            user = user_result.scalar_one_or_none()
            
            member_data = {
                "user_id": member.user_id,
                "role": member.role.value if member.role else "MEMBER",
                "joined_at": member.joined_at.isoformat() if member.joined_at else None
            }
            
            if user:
                member_data["user_info"] = {
                    "name": user.name,
                    "nickname": user.nickname,
                    "profile_image": user.profile_image,
                    "email": user.email
                }
            
            member_list.append(member_data)
        
        return {
            "status": "success",
            "project_id": project_id,
            "members": member_list,
            "member_count": len(member_list)
        }
        
    except Exception as e:
        logger.error(f"❌ 프로젝트 멤버 조회 실패: {e}")
        raise HTTPException(status_code=500, detail=f"프로젝트 멤버 조회 실패: {str(e)}")


@router.get("/users/{user_id}")
async def get_user_info(
    user_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    사용자 정보 조회
    
    Args:
        user_id: 사용자 ID
        db: 데이터베이스 세션
        
    Returns:
        dict: 사용자 정보
    """
    try:
        query = select(User).where(User.user_id == user_id)
        result = await db.execute(query)
        user = result.scalar_one_or_none()
        
        if not user:
            raise HTTPException(status_code=404, detail="사용자를 찾을 수 없습니다")
        
        return {
            "status": "success",
            "user": {
                "user_id": user.user_id,
                "email": user.email,
                "name": user.name,
                "nickname": user.nickname,
                "profile_image": user.profile_image,
                "language": user.language,
                "social_provider": user.social_provider.value if user.social_provider else None
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 사용자 정보 조회 실패: {e}")
        raise HTTPException(status_code=500, detail=f"사용자 정보 조회 실패: {str(e)}")
