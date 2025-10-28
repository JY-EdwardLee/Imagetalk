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
from chat.db.database import get_db
from chat.models.message import Message as MessageModel
from chat.models.user import User
from chat.models.project import ProjectMember, MemberRole, Project
from services.websocket_service import WebSocketService
from services.kafka_service import get_kafka_service
from schemas.chat_schemas import Message
from dependencies import get_current_user_id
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
        "active_connections": 0,  # 실제로는 WebSocketService에서 가져와야 함
        "active_projects": 0,
        "kafka_topics": ["chat-messages", "user-events", "system-events"]
    }


@router.post("/upload-image")
async def upload_image(
    image_file: UploadFile = File(...),
    project_id: int = Form(...),
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """
    이미지 업로드 API (수정된 버전)
    
    Messages 테이블에 먼저 저장하고, 실제 message_id를 사용하여
    이미지를 media-producer로 전송하고 캔버스를 생성합니다.
    """
    try:
        # 1. Messages 테이블에 먼저 저장
        message = MessageModel(
            project_id=project_id,
            sender_id=user_id,
            content="",  # 임시로 빈 문자열
            message_type="IMAGE",
            canvas_id=None,  # 나중에 업데이트
            is_deleted=False,
            is_updated=False
        )
        
        db.add(message)
        await db.commit()
        await db.refresh(message)
        
        logger.info(f"✅ Messages 테이블에 임시 메시지 저장: message_id={message.message_id}")
        
        # 2. 실제 message_id로 media-producer 호출
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "http://media-producer:8000/media/producer/message/",
                files={"media_file": (image_file.filename, image_file.file, image_file.content_type)},
                data={
                    "project_id": project_id,
                    "message_id": message.message_id,  # 실제 DB ID 사용
                    "uploader_id": user_id,
                    "tag": "chat_image"
                }
            )
            
            if response.status_code != 201:
                # 실패 시 Messages 테이블에서 삭제
                await db.delete(message)
                await db.commit()
                raise HTTPException(status_code=500, detail="이미지 업로드 실패")
        
        # 3. 이미지 URL 생성 (media-producer 응답에서 추출)
        # 실제로는 media-producer에서 반환된 URL을 사용해야 함
        image_url = f"/media/{user_id}/{image_file.filename}"
        
        # 4. 캔버스 자동 생성
        from services.image_message_service import handle_image_message
        
        message_data = {
            "user_id": user_id,
            "project_id": project_id,
            "content": image_url,
            "message_type": "IMAGE",
            "message_id": message.message_id  # 실제 DB ID 사용
        }
        
        canvas_id = await handle_image_message(message_data)
        
        # 5. Messages 테이블 업데이트 (content, canvas_id)
        message.content = image_url
        message.canvas_id = canvas_id
        await db.commit()
        
        logger.info(f"✅ 이미지 업로드 완료: message_id={message.message_id}, canvas_id={canvas_id}")
        
        return {
            "status": "success",
            "message": "이미지 업로드 및 캔버스 생성 완료",
            "data": {
                "image_url": image_url,
                "canvas_id": canvas_id,
                "message_id": message.message_id,  # 실제 DB ID
                "project_id": project_id
            }
        }
        
    except Exception as e:
        logger.error(f"❌ 이미지 업로드 실패: {e}")
        raise HTTPException(status_code=500, detail=f"이미지 업로드 실패: {str(e)}")


@router.get("/projects")
async def get_user_projects(
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """
    사용자가 속한 모든 프로젝트(채팅방) 목록 조회
    JWT 토큰에서 user_id 자동 추출
    
    Args:
        user_id: JWT 토큰에서 추출된 사용자 ID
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
        from chat.models.canvas import MediaFile
        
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
