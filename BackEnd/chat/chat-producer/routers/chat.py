"""
채팅 관련 API 라우터
===================

채팅과 관련된 REST API 엔드포인트를 정의합니다.
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks, Depends, Query, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
import sys
from pathlib import Path
import httpx
import json

# BackEnd 디렉토리를 Python path에 추가
project_root = Path(__file__).parent.parent.parent.parent  # BackEnd
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

# 절대 경로로 import
from db.database import get_db
from models.message import Message as MessageModel
from models.user import User
from models.project import ProjectMember, MemberRole, Project
from services.socketio_service import socketio_service
from services.kafka_service import get_kafka_service
from schemas.chat_schemas import Message
# from dependencies import get_current_user_id  # JWT 인증 제거
from typing import List, Optional
import logging
from datetime import datetime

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
        "active_connections": socketio_service.get_connected_users_count(),
        "active_projects": 0,
        "kafka_topics": ["chat-messages", "user-events", "system-events"]
    }


@router.get("/projects/{user_id}")
async def get_user_projects(
    user_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    사용자가 속한 모든 프로젝트(채팅방) 목록 조회
    프론트엔드에서 user_id를 경로 파라미터로 직접 전달
    
    Args:
        user_id: 사용자 ID (경로 파라미터)
        db: 데이터베이스 세션
        
    Returns:
        dict: 프로젝트 목록 (최근 메시지 포함)
    """
    try:
        # 1. 사용자가 속한 프로젝트들 조회
        project_members_query = select(ProjectMember).where(
            ProjectMember.user_id == user_id
        )
        project_members_result = await db.execute(project_members_query)
        project_members = project_members_result.scalars().all()
        
        if not project_members:
            return {
                "status": "success",
                "user_id": user_id,
                "projects": [],
                "total_count": 0
            }
        
        # 2. 각 프로젝트별로 정보 조회
        project_list = []
        for member in project_members:
            project_id = member.project_id
            
            # 프로젝트 정보 조회
            project_query = select(Project).where(Project.project_id == project_id)
            project_result = await db.execute(project_query)
            project = project_result.scalar_one_or_none()
            
            if not project:
                continue
            
            # 멤버 수 조회
            member_count_query = select(ProjectMember).where(
                ProjectMember.project_id == project_id
            )
            member_count_result = await db.execute(member_count_query)
            member_count = len(member_count_result.scalars().all())
            
            # 최근 메시지 1개 조회
            last_message_query = select(MessageModel).where(
                MessageModel.project_id == project_id,
                MessageModel.is_deleted == False
            ).order_by(desc(MessageModel.created_at)).limit(1)
            
            last_message_result = await db.execute(last_message_query)
            last_message = last_message_result.scalar_one_or_none()
            
            # 최근 메시지 데이터 포맷
            last_message_data = None
            has_image = False
            
            if last_message:
                last_message_data = {
                    "message_id": last_message.message_id,
                    "sender_id": last_message.sender_id,
                    "content": last_message.content,
                    "message_type": last_message.message_type.value if last_message.message_type else "TEXT",
                    "canvas_id": last_message.canvas_id,
                    "created_at": last_message.created_at.isoformat() if last_message.created_at else None
                }
                
                # 이미지 메시지인지 확인
                if last_message.message_type and last_message.message_type.value == "IMAGE":
                    has_image = True
            
            # 프로젝트 데이터 구성
            project_data = {
                "project_id": project.project_id,
                "project_name": project.name,
                "project_description": project.description,
                "owner_id": project.owner_id,
                "member_count": member_count,
                "last_message": last_message_data,
                "has_image": has_image,
                "unread_count": 0,  # TODO: Redis에서 읽지 않은 메시지 개수 조회
                "joined_at": member.joined_at.isoformat() if member.joined_at else None
            }
            
            project_list.append(project_data)
        
        # 최근 메시지 시간순으로 정렬
        project_list.sort(
            key=lambda x: x["last_message"]["created_at"] if x["last_message"] else "1970-01-01T00:00:00",
            reverse=True
        )
        
        return {
            "status": "success",
            "user_id": user_id,
            "projects": project_list,
            "total_count": len(project_list)
        }
        
    except Exception as e:
        logger.error(f"❌ 프로젝트 목록 조회 실패: {e}")
        raise HTTPException(status_code=500, detail=f"프로젝트 목록 조회 실패: {str(e)}")

@router.get("/projects/{project_id}/users")
async def get_project_users(
    project_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    특정 프로젝트(채팅방)의 사용자 목록 조회 (DB에서 조회)
    
    Args:
        project_id: 프로젝트 ID
        db: 데이터베이스 세션
        
    Returns:
        dict: 사용자 목록
    """
    try:
        # 프로젝트 멤버 조회
        query = select(ProjectMember).where(ProjectMember.project_id == project_id)
        result = await db.execute(query)
        members = result.scalars().all()
        
        # 사용자 정보도 함께 조회
        user_list = []
        for member in members:
            # 사용자 정보 조회
            user_query = select(User).where(User.user_id == member.user_id)
            user_result = await db.execute(user_query)
            user = user_result.scalar_one_or_none()
            
            user_data = {
                "user_id": member.user_id,
                "role": member.role.value if member.role else "MEMBER",
                "joined_at": member.joined_at.isoformat() if member.joined_at else None
            }
            
            if user:
                # social_provider 안전하게 처리
                social_provider_value = None
                try:
                    if user.social_provider:
                        social_provider_value = user.social_provider.value
                except (AttributeError, ValueError, TypeError):
                    # Enum 값이 올바르지 않은 경우 문자열로 직접 접근
                    try:
                        social_provider_value = str(user.social_provider)
                    except:
                        social_provider_value = None
                
                user_data["user_info"] = {
                    "name": user.name,
                    "nickname": user.nickname,
                    "profile_image": user.profile_image,
                    "email": user.email,
                    "social_provider": social_provider_value
                }
            
            user_list.append(user_data)
        
        return {
            "status": "success",
            "project_id": project_id,
            "users": user_list,
            "user_count": len(user_list)
        }
        
    except Exception as e:
        logger.error(f"❌ 프로젝트 사용자 조회 실패: {e}")
        raise HTTPException(status_code=500, detail=f"프로젝트 사용자 조회 실패: {str(e)}")


@router.get("/projects/{project_id}/messages")
async def get_project_messages(
    project_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    특정 프로젝트의 채팅 메시지 목록 조회
    
    Args:
        project_id: 프로젝트 ID
        db: 데이터베이스 세션
        
    Returns:
        dict: 메시지 목록
    """
    try:
        # 메시지 조회 (최신순 정렬)
        query = select(MessageModel).where(
            MessageModel.project_id == project_id,
            MessageModel.is_deleted == False
        ).order_by(desc(MessageModel.created_at))
        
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
                "canvas_id": msg.canvas_id,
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
            "count": len(message_list)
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
        
        # social_provider 안전하게 처리
        social_provider_value = None
        try:
            if user.social_provider:
                social_provider_value = user.social_provider.value
        except (AttributeError, ValueError, TypeError):
            # Enum 값이 올바르지 않은 경우 문자열로 직접 접근
            try:
                social_provider_value = str(user.social_provider)
            except:
                social_provider_value = None
        
        return {
            "status": "success",
            "user": {
                "user_id": user.user_id,
                "email": user.email,
                "name": user.name,
                "nickname": user.nickname,
                "profile_image": user.profile_image,
                "language": user.language,
                "social_provider": social_provider_value
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 사용자 정보 조회 실패: {e}")
        raise HTTPException(status_code=500, detail=f"사용자 정보 조회 실패: {str(e)}")
