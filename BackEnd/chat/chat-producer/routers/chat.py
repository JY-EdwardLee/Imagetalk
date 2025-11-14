"""
채팅 관련 API 라우터
===================

채팅과 관련된 REST API 엔드포인트를 정의합니다.
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks, Depends, Query, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, update, delete, func, and_, or_
import sys
from pathlib import Path
import json

# BackEnd 디렉토리를 Python path에 추가
project_root = Path(__file__).parent.parent.parent.parent  # BackEnd
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

# chat-producer 디렉토리를 Python path에 추가 (dependencies import 전에)
chat_producer_root = Path(__file__).parent.parent
if str(chat_producer_root) not in sys.path:
    sys.path.insert(0, str(chat_producer_root))

# 절대 경로로 import
from db.database import get_db
from models.message import Message as MessageModel
from models.user import User
from models.project import ProjectMember, MemberRole, Project
from models.friend import Friend, FriendStatus
from models.notification import Notification, NotificationType
from services.socketio_service import socketio_service, sio
from services.kafka_service import get_kafka_service
from schemas.chat_schemas import Message, CreateGroupChatRequest, InviteMemberRequest, TransferOwnershipRequest

# chat-producer의 dependencies.py를 명시적으로 import (auth_service와 구분)
# sys.path에 chat_producer_root를 먼저 추가했으므로 chat-producer/dependencies.py가 우선
import dependencies as chat_dependencies
get_current_user_id = chat_dependencies.get_current_user_id  # JWT 인증 추가
from typing import List, Optional
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

router = APIRouter()

async def get_unread_count(user_id: int, project_id: int) -> int:
    """
    Redis에서 읽지 않은 메시지 개수 조회
    
    Args:
        user_id: 사용자 ID
        project_id: 프로젝트 ID (채팅방 ID)
        
    Returns:
        읽지 않은 메시지 개수
    """
    try:
        from redis_service import get_redis_service
        redis_service = get_redis_service()
        
        # Redis 연결 확인
        if not redis_service.redis_client:
            logger.warning(f"⚠️ Redis 연결이 없습니다. user_id={user_id}, project_id={project_id}")
            # Redis 연결 시도
            try:
                await redis_service.connect()
            except Exception as conn_error:
                logger.error(f"❌ Redis 연결 실패: {conn_error}")
                return 0
        
        count = await redis_service.get_unread_count(user_id, project_id)
        logger.debug(f"📊 읽지 않은 메시지 개수 조회: user_id={user_id}, project_id={project_id}, count={count}")
        return count
    except Exception as e:
        logger.error(f"❌ 읽지 않은 메시지 개수 조회 실패: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return 0  # 실패 시 0 반환

def get_chat_type(project: Project) -> str:
    """채팅방 타입 구분"""
    if project.is_private == True:
        return "direct"  # 1대1 채팅방
    else:
        return "group"   # 단체 프로젝트 채팅방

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
    current_user_id: int = Depends(get_current_user_id),  # JWT 인증
    db: AsyncSession = Depends(get_db)
):
    """
    사용자가 속한 모든 프로젝트(채팅방) 목록 조회
    프론트엔드에서 user_id를 경로 파라미터로 직접 전달
    
    Args:
        user_id: 사용자 ID (경로 파라미터)
        current_user_id: JWT 토큰에서 추출한 현재 사용자 ID
        db: 데이터베이스 세션
        
    Returns:
        dict: 프로젝트 목록 (최근 메시지 포함)
    """
    # JWT 토큰의 user_id와 경로 파라미터의 user_id 일치 확인
    logger.info(f"🔐 프로젝트 목록 조회: 경로 파라미터 user_id={user_id}, JWT 토큰 user_id={current_user_id}")
    if current_user_id != user_id:
        logger.warning(f"⚠️ 권한 오류: JWT 토큰의 user_id({current_user_id})와 경로 파라미터 user_id({user_id}) 불일치")
        raise HTTPException(
            status_code=403,
            detail=f"자신의 프로젝트만 조회할 수 있습니다. (토큰 user_id: {current_user_id}, 요청 user_id: {user_id})"
        )
    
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
            
            # 멤버 수 조회 (DB 컬럼에서 직접 읽기)
            member_count = project.member_count if project.member_count is not None else 0
            
            # 1대1 채팅방인 경우 상대방 닉네임 조회
            display_name = project.name  # 기본값
            if get_chat_type(project) == "direct":
                # 상대방(현재 사용자가 아닌 멤버) 찾기
                other_member_query = select(ProjectMember).where(
                    and_(
                        ProjectMember.project_id == project_id,
                        ProjectMember.user_id != user_id
                    )
                )
                other_member_result = await db.execute(other_member_query)
                other_member = other_member_result.scalar_one_or_none()
                
                if other_member:
                    # 상대방 사용자 정보 조회 (최신 닉네임)
                    other_user_query = select(User).where(User.user_id == other_member.user_id)
                    other_user_result = await db.execute(other_user_query)
                    other_user = other_user_result.scalar_one_or_none()
                    if other_user:
                        display_name = other_user.nickname or other_user.name
            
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
                "project_name": display_name,  # 1대1 채팅방은 상대방 닉네임, 단체는 프로젝트 이름
                "project_description": project.description,
                "chat_type": get_chat_type(project),  # 채팅방 타입 추가
                "is_private": project.is_private,
                "max_members": project.max_members,
                "owner_id": project.owner_id,
                "member_count": member_count,
                "last_message": last_message_data,
                "has_image": has_image,
                "unread_count": await get_unread_count(user_id, project_id),  # Redis에서 읽지 않은 메시지 개수 조회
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

@router.delete("/projects/{project_id}/leave")
async def leave_chat_room(
    project_id: int,
    current_user_id: int = Depends(get_current_user_id),  # JWT 인증
    db: AsyncSession = Depends(get_db)
):
    """
    채팅방 나가기 (개인채팅/그룹채팅)
    
    Args:
        project_id: 프로젝트 ID (채팅방 ID)
        current_user_id: JWT 토큰에서 추출한 현재 사용자 ID
        db: 데이터베이스 세션
        
    Returns:
        dict: 나가기 결과
    """
    try:
        # 1. 프로젝트 존재 확인
        project_query = select(Project).where(Project.project_id == project_id)
        project_result = await db.execute(project_query)
        project = project_result.scalar_one_or_none()
        
        if not project:
            raise HTTPException(status_code=404, detail="채팅방을 찾을 수 없습니다.")
        
        # 2. 사용자가 해당 프로젝트의 멤버인지 확인
        member_query = select(ProjectMember).where(
            and_(
                ProjectMember.project_id == project_id,
                ProjectMember.user_id == current_user_id
            )
        )
        member_result = await db.execute(member_query)
        member = member_result.scalar_one_or_none()
        
        if not member:
            raise HTTPException(status_code=403, detail="해당 채팅방의 멤버가 아닙니다.")
        
        # 3. 현재 멤버 수 확인
        current_members_query = select(ProjectMember).where(
            ProjectMember.project_id == project_id
        )
        current_members_result = await db.execute(current_members_query)
        current_members = current_members_result.scalars().all()
        current_member_count = len(current_members)
        
        # 4. 프로젝트 소유자는 나갈 수 없음 (그룹채팅의 경우, 단 혼자 남았을 때는 예외)
        if project.owner_id == current_user_id and not project.is_private:
            # 방장이 혼자 남았을 때는 나갈 수 있음
            if current_member_count > 1:
                raise HTTPException(status_code=403, detail="그룹채팅방의 소유자는 나갈 수 없습니다. 프로젝트를 삭제하거나 소유권을 양도하세요.")
        
        # 5. ProjectMember에서 제거
        from sqlalchemy import delete
        delete_member_query = delete(ProjectMember).where(
            and_(
                ProjectMember.project_id == project_id,
                ProjectMember.user_id == current_user_id
            )
        )
        await db.execute(delete_member_query)
        await db.commit()
        
        # 6. 프로젝트 멤버 수 업데이트
        remaining_members_query = select(ProjectMember).where(
            ProjectMember.project_id == project_id
        )
        remaining_members_result = await db.execute(remaining_members_query)
        remaining_members = remaining_members_result.scalars().all()
        new_member_count = len(remaining_members)
        
        # 프로젝트 멤버 수 업데이트
        update_project_query = update(Project).where(
            Project.project_id == project_id
        ).values(member_count=new_member_count)
        await db.execute(update_project_query)
        await db.commit()
        
        # 7. 멤버 수가 0이 되면 프로젝트 삭제 (1대1 채팅 및 그룹 채팅 모두)
        if new_member_count == 0:
            logger.info(f"🗑️ 채팅방 삭제 시작: project_id={project_id} (멤버 수 0, is_private={project.is_private})")
            
            try:
                # 프로젝트 관련 데이터 삭제
                from models.canvas import CanvasRoom, MediaFile
                from models.project import ProjectInvite
                
                # 1. Message 및 관련 데이터 삭제
                from models.message import MessageMention
                
                # 1-1. MessageMention 삭제 (Message 삭제 전에 먼저 삭제)
                # 프로젝트의 모든 메시지 ID 조회
                message_ids_query = select(MessageModel.message_id).where(
                    MessageModel.project_id == project_id
                )
                message_ids_result = await db.execute(message_ids_query)
                message_ids = [row[0] for row in message_ids_result.all()]
                
                if message_ids:
                    delete_mentions_query = delete(MessageMention).where(
                        MessageMention.message_id.in_(message_ids)
                    )
                    await db.execute(delete_mentions_query)
                    logger.info(f"✅ 메시지 멘션 삭제 완료: project_id={project_id}, message_count={len(message_ids)}")
                
                # 1-2. Message 삭제
                delete_messages_query = delete(MessageModel).where(
                    MessageModel.project_id == project_id
                )
                await db.execute(delete_messages_query)
                logger.info(f"✅ 메시지 삭제 완료: project_id={project_id}")
                
                # 2. CanvasRoom 및 관련 데이터 삭제 (수동 삭제 - MySQL에 FOREIGN KEY CASCADE가 없으므로)
                from models.canvas import CanvasLayer, CanvasLayerObject, CanvasLayerComment, CanvasCommentThread
                
                # 2-1. 프로젝트의 모든 CanvasRoom 조회 (Redis 삭제를 위해 먼저 조회)
                canvas_rooms_query = select(CanvasRoom).where(
                    CanvasRoom.project_id == project_id
                )
                canvas_rooms_result = await db.execute(canvas_rooms_query)
                canvas_rooms = canvas_rooms_result.scalars().all()
                canvas_ids = [room.canvas_id for room in canvas_rooms]
                
                if canvas_ids:
                    # 2-2. 각 CanvasRoom의 CanvasLayer 조회
                    canvas_layers_query = select(CanvasLayer).where(
                        CanvasLayer.canvas_id.in_(canvas_ids)
                    )
                    canvas_layers_result = await db.execute(canvas_layers_query)
                    canvas_layers = canvas_layers_result.scalars().all()
                    canvas_layer_ids = [layer.canvas_layer_id for layer in canvas_layers]
                    
                    if canvas_layer_ids:
                        # 2-3. CanvasCommentThread 삭제 (가장 하위 레벨)
                        delete_threads_query = delete(CanvasCommentThread).where(
                            CanvasCommentThread.layer_comment_id.in_(
                                select(CanvasLayerComment.layer_comment_id).where(
                                    CanvasLayerComment.canvas_layer_id.in_(canvas_layer_ids)
                                )
                            )
                        )
                        await db.execute(delete_threads_query)
                        logger.info(f"✅ 캔버스 댓글 스레드 삭제 완료: project_id={project_id}")
                        
                        # 2-4. CanvasLayerComment 삭제
                        delete_comments_query = delete(CanvasLayerComment).where(
                            CanvasLayerComment.canvas_layer_id.in_(canvas_layer_ids)
                        )
                        await db.execute(delete_comments_query)
                        logger.info(f"✅ 캔버스 댓글 삭제 완료: project_id={project_id}")
                        
                        # 2-5. CanvasLayerObject 삭제
                        delete_objects_query = delete(CanvasLayerObject).where(
                            CanvasLayerObject.canvas_layer_id.in_(canvas_layer_ids)
                        )
                        await db.execute(delete_objects_query)
                        logger.info(f"✅ 캔버스 객체 삭제 완료: project_id={project_id}")
                    
                    # 2-6. CanvasLayer 삭제
                    delete_layers_query = delete(CanvasLayer).where(
                        CanvasLayer.canvas_id.in_(canvas_ids)
                    )
                    await db.execute(delete_layers_query)
                    logger.info(f"✅ 캔버스 레이어 삭제 완료: project_id={project_id}")
                
                # 2-7. CanvasRoom 삭제
                delete_canvas_rooms_query = delete(CanvasRoom).where(
                    CanvasRoom.project_id == project_id
                )
                await db.execute(delete_canvas_rooms_query)
                logger.info(f"✅ 캔버스 방 삭제 완료: project_id={project_id}")
                
                # 3. MediaFile 삭제
                delete_media_files_query = delete(MediaFile).where(
                    MediaFile.project_id == project_id
                )
                await db.execute(delete_media_files_query)
                logger.info(f"✅ 미디어 파일 삭제 완료: project_id={project_id}")
                
                # 4. ProjectInvite 삭제
                delete_invites_query = delete(ProjectInvite).where(
                    ProjectInvite.project_id == project_id
                )
                await db.execute(delete_invites_query)
                logger.info(f"✅ 프로젝트 초대 삭제 완료: project_id={project_id}")
                
                # 5. ProjectMember 삭제 (이미 비어있지만 확실히 하기 위해)
                delete_all_members_query = delete(ProjectMember).where(
                    ProjectMember.project_id == project_id
                )
                await db.execute(delete_all_members_query)
                logger.info(f"✅ 프로젝트 멤버 삭제 완료: project_id={project_id}")
                
                # 6. Project 삭제
                delete_project_query = delete(Project).where(
                    Project.project_id == project_id
                )
                await db.execute(delete_project_query)
                await db.commit()
                logger.info(f"✅ 프로젝트 삭제 완료: project_id={project_id}")
                
                # 7. Redis 데이터 정리
                try:
                    from redis_service import get_redis_service
                    redis_service = get_redis_service()
                    
                    if redis_service.redis_client:
                        # 마지막 메시지 삭제
                        last_message_key = f"last_message:{project_id}"
                        await redis_service.redis_client.delete(last_message_key)
                        
                        # 메시지 배열 삭제
                        messages_key = f"chat:messages:{project_id}"
                        await redis_service.redis_client.delete(messages_key)
                        
                        # 캔버스 관련 Redis 데이터 삭제
                        # 프로젝트의 모든 canvas_id에 대한 캔버스 데이터 삭제
                        if canvas_ids:
                            for canvas_id in canvas_ids:
                                # 캔버스 레이어별 댓글 및 객체 데이터 삭제
                                canvas_pattern = f"canvas:{canvas_id}:*"
                                # Redis KEYS 명령으로 패턴 매칭 (주의: 프로덕션에서는 SCAN 사용 권장)
                                keys = await redis_service.redis_client.keys(canvas_pattern)
                                if keys:
                                    await redis_service.redis_client.delete(*keys)
                                    logger.info(f"✅ 캔버스 Redis 데이터 삭제: canvas_id={canvas_id}, keys_count={len(keys)}")
                        
                        # 읽지 않은 메시지 카운트 삭제 (모든 사용자)
                        # 패턴 매칭으로 삭제하기 어려우므로 TTL에 맡김
                    
                    logger.info(f"✅ Redis 데이터 삭제 완료: project_id={project_id}")
                except Exception as redis_error:
                    logger.warning(f"⚠️ Redis 데이터 삭제 실패 (무시하고 계속 진행): {redis_error}")
                
                # 프로젝트 삭제 알림은 불필요 (멤버가 없어서 알림을 받을 사람이 없음)
                
                return {
                    "status": "success",
                    "message": "채팅방에서 나갔습니다. (채팅방이 삭제되었습니다.)",
                    "project_id": project_id,
                    "user_id": current_user_id,
                    "member_count": 0,
                    "project_deleted": True,
                    "timestamp": datetime.now().isoformat()
                }
                
            except Exception as delete_error:
                logger.error(f"❌ 프로젝트 삭제 실패: {delete_error}")
                import traceback
                logger.error(traceback.format_exc())
                await db.rollback()
                # 삭제 실패해도 나가기는 성공한 것으로 처리
                logger.warning(f"⚠️ 프로젝트 삭제 실패했지만 사용자는 나갔습니다: project_id={project_id}")
        
        # 6. 시스템 메시지 저장 (사용자가 나갔습니다)
        try:
            from services.socketio_service import save_system_message
            
            # 사용자 정보 조회
            user_query = select(User).where(User.user_id == current_user_id)
            user_result = await db.execute(user_query)
            user = user_result.scalar_one_or_none()
            
            if user:
                user_name = user.nickname or user.name or "사용자"
                system_message = f"{user_name}님이 나갔습니다."
                message_id = await save_system_message(project_id, system_message, sender_id=current_user_id)
                if message_id:
                    logger.info(f"✅ 시스템 메시지 저장 완료: {system_message}, message_id={message_id}")
                else:
                    logger.error(f"❌ 시스템 메시지 저장 실패: {system_message} (message_id=None)")
        except Exception as system_msg_error:
            logger.error(f"❌ 시스템 메시지 저장 실패 (예외 발생): {system_msg_error}")
            import traceback
            logger.error(traceback.format_exc())
        
        # 7. Socket.IO로 다른 사용자들에게 나가기 알림
        try:
            from services.socketio_service import sio
            
            # 시스템 메시지 content 생성 (DB 저장 내용과 동일)
            user_name = None
            if user:
                user_name = user.nickname or user.name or "사용자"
            else:
                # 사용자 정보가 없으면 기본값 사용
                user_name = "사용자"
            system_content = f"{user_name}님이 나갔습니다."
            
            # 방의 다른 사용자들에게 알림
            await sio.emit('user_left_chat', {
                'project_id': project_id,
                'user_id': current_user_id,
                'member_count': new_member_count,
                'content': system_content,  # DB 저장 내용과 동일
                'timestamp': datetime.now().isoformat()
            }, room=str(project_id))
            
            # 사용자가 속한 Socket.IO 방에서도 제거
            user_sid = None
            for sid, user_info in socketio_service.connected_users.items():
                if user_info.get('user_id') == current_user_id:
                    user_sid = sid
                    break
            
            if user_sid:
                await socketio_service.leave_room(user_sid, str(project_id))
            
            logger.info(f"✅ 사용자 {current_user_id}가 채팅방 {project_id}에서 나감 (멤버 수: {new_member_count})")
        except Exception as socket_error:
            logger.warning(f"⚠️ Socket.IO 알림 실패 (무시하고 계속 진행): {socket_error}")
        
        return {
            "status": "success",
            "message": "채팅방에서 나갔습니다.",
            "project_id": project_id,
            "user_id": current_user_id,
            "member_count": new_member_count,
            "timestamp": datetime.now().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 채팅방 나가기 실패: {e}")
        import traceback
        logger.error(traceback.format_exc())
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"채팅방 나가기 실패: {str(e)}")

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
    current_user_id: int = Depends(get_current_user_id),  # JWT 인증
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
                media_query = select(MediaFile).where(
                    MediaFile.message_id == msg.message_id,
                    MediaFile.tag == "chat-image"  # chat-producer에서 저장한 것만
                ).order_by(desc(MediaFile.created_at))  # 가장 최근 것 우선
                media_result = await db.execute(media_query)
                media = media_result.scalars().first()  # 여러 개가 있어도 첫 번째만 가져옴
                
                if media:
                    message_data["media"] = {
                        "media_id": media.id,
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
    current_user_id: int = Depends(get_current_user_id),  # JWT 인증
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
        
        # 프로젝트 정보 조회 (member_count 포함)
        project_query = select(Project).where(Project.project_id == project_id)
        project_result = await db.execute(project_query)
        project = project_result.scalar_one_or_none()
        
        # DB 컬럼에서 member_count 읽기 (없으면 계산값 사용)
        member_count = project.member_count if project and project.member_count is not None else len(member_list)
        
        return {
            "status": "success",
            "project_id": project_id,
            "members": member_list,
            "member_count": member_count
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


@router.get("/friends")
async def get_friends(
    user_id: int = Query(...),
    current_user_id: int = Depends(get_current_user_id),  # JWT 인증
    db: AsyncSession = Depends(get_db)
):
    """
    친구 목록 조회
    
    Args:
        user_id: 사용자 ID
        db: 데이터베이스 세션
        
    Returns:
        dict: 친구 목록
    """
    try:
        # 친구 관계 조회 (양방향)
        friends_query = select(Friend).where(
            and_(
                or_(
                    Friend.requester_id == user_id,
                    Friend.receiver_id == user_id
                ),
                Friend.status == FriendStatus.ACCEPTED
            )
        )
        friends_result = await db.execute(friends_query)
        friends = friends_result.scalars().all()
        
        friend_list = []
        for friend in friends:
            # 친구 ID 결정
            friend_user_id = friend.receiver_id if friend.requester_id == user_id else friend.requester_id
            
            # 친구 정보 조회
            friend_user_query = select(User).where(User.user_id == friend_user_id)
            friend_user_result = await db.execute(friend_user_query)
            friend_user = friend_user_result.scalar_one_or_none()
            
            if friend_user:
                friend_list.append({
                    "user_id": friend_user.user_id,
                    "name": friend_user.name,
                    "nickname": friend_user.nickname,
                    "profile_image": friend_user.profile_image
                })
        
        return {
            "status": "success",
            "friends": friend_list,
            "count": len(friend_list)
        }
        
    except Exception as e:
        logger.error(f"❌ 친구 목록 조회 실패: {e}")
        raise HTTPException(status_code=500, detail=f"친구 목록 조회 실패: {str(e)}")


@router.post("/direct-chat")
async def create_direct_chat(
    friend_id: int,
    user_id: int = Query(...),
    current_user_id: int = Depends(get_current_user_id),  # JWT 인증
    db: AsyncSession = Depends(get_db)
):
    """
    1대1 채팅방 생성
    
    Args:
        friend_id: 친구 ID
        user_id: 현재 사용자 ID (Query 파라미터)
        current_user_id: JWT 토큰에서 추출한 현재 사용자 ID
        db: 데이터베이스 세션
        
    Returns:
        dict: 생성된 채팅방 정보
    """
    try:
        # 1. 친구 관계 확인 (양방향)
        friend_query = select(Friend).where(
            and_(
                or_(
                    and_(Friend.requester_id == user_id, Friend.receiver_id == friend_id),
                    and_(Friend.requester_id == friend_id, Friend.receiver_id == user_id)
                ),
                Friend.status == FriendStatus.ACCEPTED
            )
        )
        friend_result = await db.execute(friend_query)
        friend = friend_result.scalar_one_or_none()
        
        if not friend:
            raise HTTPException(status_code=400, detail="친구 관계가 아닙니다.")
        
        # 2. 기존 1대1 채팅방 확인
        # 두 사용자가 모두 속한 비공개 프로젝트(1대1 채팅방) 찾기
        from sqlalchemy import exists
        
        # 두 사용자가 모두 속한 프로젝트 찾기 (EXISTS 사용)
        existing_chat_query = select(Project).where(
            and_(
                Project.is_private == True,
                Project.max_members == 2,
                exists().where(
                    and_(
                        ProjectMember.project_id == Project.project_id,
                        ProjectMember.user_id == user_id
                    )
                ),
                exists().where(
                    and_(
                        ProjectMember.project_id == Project.project_id,
                        ProjectMember.user_id == friend_id
                    )
                )
            )
        ).limit(1)
        
        existing_chat_result = await db.execute(existing_chat_query)
        existing_chat = existing_chat_result.scalar_one_or_none()
        
        if existing_chat:
            # 기존 채팅방 반환 - 상대방 닉네임 조회
            # 1대1 채팅방의 다른 멤버(상대방) 찾기
            members_query = select(ProjectMember).where(
                and_(
                    ProjectMember.project_id == existing_chat.project_id,
                    ProjectMember.user_id != user_id
                )
            )
            members_result = await db.execute(members_query)
            other_member = members_result.scalar_one_or_none()
            
            # 상대방 닉네임 조회 (최신 정보)
            other_user_nickname = existing_chat.name  # 기본값
            if other_member:
                other_user_query = select(User).where(User.user_id == other_member.user_id)
                other_user_result = await db.execute(other_user_query)
                other_user = other_user_result.scalar_one_or_none()
                if other_user:
                    other_user_nickname = other_user.nickname or other_user.name
            
            return {
                "status": "success",
                "project_id": existing_chat.project_id,
                "name": other_user_nickname,  # 상대방 닉네임 반환
                "is_existing": True
            }
        
        # 3. 새 1대1 채팅방 생성
        friend_user_query = select(User).where(User.user_id == friend_id)
        friend_user_result = await db.execute(friend_user_query)
        friend_user = friend_user_result.scalar_one_or_none()
        
        if not friend_user:
            raise HTTPException(status_code=404, detail="친구를 찾을 수 없습니다.")
        
        # 현재 사용자 정보 조회
        current_user_query = select(User).where(User.user_id == user_id)
        current_user_result = await db.execute(current_user_query)
        current_user = current_user_result.scalar_one_or_none()
        
        if not current_user:
            raise HTTPException(status_code=404, detail="사용자를 찾을 수 없습니다.")
        
        # 4. 프로젝트 생성
        project = Project(
            name=f"{current_user.name} & {friend_user.name}",
            description="1대1 채팅",
            is_private=True,
            max_members=2,
            owner_id=user_id,
            member_count=0  # 초기값: 멤버 추가 후 업데이트
        )
        
        db.add(project)
        await db.commit()
        await db.refresh(project)
        
        # 5. 프로젝트 멤버 추가
        members = [
            ProjectMember(
                user_id=user_id,
                project_id=project.project_id,
                role=MemberRole.OWNER
            ),
            ProjectMember(
                user_id=friend_id,
                project_id=project.project_id,
                role=MemberRole.MEMBER
            )
        ]
        
        for member in members:
            db.add(member)
        
        await db.commit()
        
        # 6. member_count 업데이트
        await db.execute(
            update(Project)
            .where(Project.project_id == project.project_id)
            .values(member_count=len(members))
        )
        await db.commit()
        
        # 상대방 닉네임 반환 (최신 정보)
        friend_nickname = friend_user.nickname or friend_user.name
        
        return {
            "status": "success",
            "project_id": project.project_id,
            "name": friend_nickname,  # 상대방 닉네임 반환
            "is_existing": False
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 1대1 채팅방 생성 실패: {e}")
        raise HTTPException(status_code=500, detail=f"1대1 채팅방 생성 실패: {str(e)}")


@router.post("/group-chat")
async def create_group_chat(
    request: CreateGroupChatRequest,
    user_id: int = Query(...),
    current_user_id: int = Depends(get_current_user_id),  # JWT 인증
    db: AsyncSession = Depends(get_db)
):
    """
    그룹 채팅방 생성
    
    Args:
        request: 그룹 채팅방 생성 요청 (이름, 설명, 친구 리스트, 최대 인원)
        user_id: 현재 사용자 ID (Query 파라미터)
        current_user_id: JWT 토큰에서 추출한 현재 사용자 ID
        db: 데이터베이스 세션
        
    Returns:
        dict: 생성된 채팅방 정보
    """
    try:
        # 1. JWT 토큰의 user_id와 Query 파라미터의 user_id 일치 확인
        if user_id != current_user_id:
            raise HTTPException(status_code=403, detail="권한이 없습니다. 토큰의 사용자 ID와 일치하지 않습니다.")
        
        # 2. 그룹 채팅방 최대 인원 수 (고정값: 10)
        MAX_GROUP_MEMBERS = 10
        
        # 3. 이메일로 사용자 조회 (참여자들)
        from sqlalchemy import or_, and_
        participant_users = []
        invalid_emails = []
        
        for email in request.participant_emails:
            # 이메일로 사용자 조회
            user_query = select(User).where(User.email == email)
            user_result = await db.execute(user_query)
            user = user_result.scalar_one_or_none()
            
            if not user:
                invalid_emails.append(email)
            elif user.user_id == user_id:
                # 자신은 제외 (생성자는 이미 포함됨)
                continue
            else:
                participant_users.append(user)
        
        if invalid_emails:
            raise HTTPException(
                status_code=404,
                detail=f"다음 이메일의 사용자를 찾을 수 없습니다: {invalid_emails}"
            )
        
        if not participant_users:
            raise HTTPException(
                status_code=400,
                detail="초대할 친구가 없습니다."
            )
        
        # 4. 최대 인원 수 검증 (생성자 + 참여자 수)
        total_members = 1 + len(participant_users)  # 생성자 + 참여자들
        if total_members > MAX_GROUP_MEMBERS:
            raise HTTPException(
                status_code=400, 
                detail=f"최대 인원 수({MAX_GROUP_MEMBERS})를 초과합니다. 생성자 포함 총 {total_members}명입니다."
            )
        
        # 5. 참여자 user_id 추출 (친구 관계 확인 없이 모든 참여자 포함)
        valid_participant_ids = [user.user_id for user in participant_users]
        
        if not valid_participant_ids:
            raise HTTPException(
                status_code=400,
                detail="초대할 참여자가 없습니다."
            )
        
        # 6. 사용자 정보 조회 (생성자)
        current_user_query = select(User).where(User.user_id == user_id)
        current_user_result = await db.execute(current_user_query)
        current_user = current_user_result.scalar_one_or_none()
        
        if not current_user:
            raise HTTPException(status_code=404, detail="사용자를 찾을 수 없습니다.")
        
        # 7. 프로젝트 생성 (그룹 채팅방: is_private=False, max_members=10 고정)
        total_members = 1 + len(valid_participant_ids)  # 생성자 + 참여자들
        project = Project(
            name=request.name,
            description=request.description or "",
            is_private=False,  # 그룹 채팅방
            max_members=MAX_GROUP_MEMBERS,  # 고정값: 10
            owner_id=user_id,
            member_count=0  # 초기값: 멤버 추가 후 업데이트
        )
        
        db.add(project)
        await db.commit()
        await db.refresh(project)
        
        logger.info(f"✅ 그룹 채팅방 프로젝트 생성 완료: project_id={project.project_id}, name={request.name}")
        
        # 8. 프로젝트 멤버 추가
        members = [
            ProjectMember(
                user_id=user_id,
                project_id=project.project_id,
                role=MemberRole.OWNER
            )
        ]
        
        # 초대받은 참여자들을 멤버로 추가
        for participant_id in valid_participant_ids:
            members.append(
                ProjectMember(
                    user_id=participant_id,
                    project_id=project.project_id,
                    role=MemberRole.MEMBER
                )
            )
        
        for member in members:
            db.add(member)
        
        await db.commit()
        
        # 9. member_count 업데이트
        await db.execute(
            update(Project)
            .where(Project.project_id == project.project_id)
            .values(member_count=len(members))
        )
        await db.commit()
        
        logger.info(f"✅ 그룹 채팅방 멤버 추가 완료: project_id={project.project_id}, 총 {len(members)}명")
        
        # 10. 응답 데이터 구성
        member_info = []
        for member in members:
            member_user_query = select(User).where(User.user_id == member.user_id)
            member_user_result = await db.execute(member_user_query)
            member_user = member_user_result.scalar_one_or_none()
            if member_user:
                member_info.append({
                    "user_id": member.user_id,
                    "name": member_user.name,
                    "nickname": member_user.nickname,
                    "role": member.role.value if hasattr(member.role, 'value') else str(member.role)
                })
        
        return {
            "status": "success",
            "project_id": project.project_id,
            "name": project.name,
            "description": project.description,
            "max_members": project.max_members,
            "member_count": len(members),
            "members": member_info,
            "is_private": False,
            "created_at": project.created_at.isoformat() if project.created_at else None
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 그룹 채팅방 생성 실패: {e}")
        import traceback
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"그룹 채팅방 생성 실패: {str(e)}")


@router.post("/projects/{project_id}/invite")
async def invite_member_to_group_chat(
    project_id: int,
    request: InviteMemberRequest,
    current_user_id: int = Depends(get_current_user_id),  # JWT 인증
    db: AsyncSession = Depends(get_db)
):
    """
    그룹 채팅방에 멤버 초대
    
    Args:
        project_id: 프로젝트 ID (채팅방 ID)
        request: 멤버 초대 요청 (user_email)
        current_user_id: JWT 토큰에서 추출한 현재 사용자 ID
        db: 데이터베이스 세션
        
    Returns:
        dict: 초대 결과
    """
    try:
        # 1. 프로젝트 존재 확인
        project_query = select(Project).where(Project.project_id == project_id)
        project_result = await db.execute(project_query)
        project = project_result.scalar_one_or_none()
        
        if not project:
            raise HTTPException(status_code=404, detail="채팅방을 찾을 수 없습니다.")
        
        # 2. 그룹 채팅방인지 확인 (1대1 채팅은 초대 불가)
        if project.is_private:
            raise HTTPException(status_code=403, detail="1대1 채팅방에는 멤버를 초대할 수 없습니다.")
        
        # 3. 현재 사용자가 프로젝트 멤버인지 확인 (소유자 제한 제거 - 모든 멤버가 초대 가능)
        member_check_query = select(ProjectMember).where(
            and_(
                ProjectMember.project_id == project_id,
                ProjectMember.user_id == current_user_id
            )
        )
        member_check_result = await db.execute(member_check_query)
        member_check = member_check_result.scalar_one_or_none()
        
        if not member_check:
            raise HTTPException(status_code=403, detail="채팅방의 멤버만 다른 멤버를 초대할 수 있습니다.")
        
        # 4. 최대 인원 수 확인
        MAX_GROUP_MEMBERS = 10
        current_member_count = project.member_count or 0
        if current_member_count >= MAX_GROUP_MEMBERS:
            raise HTTPException(status_code=400, detail=f"그룹 채팅방의 최대 인원 수({MAX_GROUP_MEMBERS}명)에 도달했습니다.")
        
        # 5. 이메일로 사용자 조회
        user_query = select(User).where(User.email == request.user_email)
        user_result = await db.execute(user_query)
        invited_user = user_result.scalar_one_or_none()
        
        if not invited_user:
            raise HTTPException(status_code=404, detail=f"이메일 '{request.user_email}'에 해당하는 사용자를 찾을 수 없습니다.")
        
        # 6. 이미 멤버인지 확인
        existing_member_query = select(ProjectMember).where(
            and_(
                ProjectMember.project_id == project_id,
                ProjectMember.user_id == invited_user.user_id
            )
        )
        existing_member_result = await db.execute(existing_member_query)
        existing_member = existing_member_result.scalar_one_or_none()
        
        if existing_member:
            raise HTTPException(status_code=400, detail="이미 채팅방의 멤버입니다.")
        
        # 7. ProjectMember 추가
        new_member = ProjectMember(
            user_id=invited_user.user_id,
            project_id=project_id,
            role=MemberRole.MEMBER
        )
        db.add(new_member)
        await db.commit()
        await db.refresh(new_member)
        
        # 8. 프로젝트 멤버 수 업데이트
        new_member_count = current_member_count + 1
        update_project_query = update(Project).where(
            Project.project_id == project_id
        ).values(member_count=new_member_count)
        await db.execute(update_project_query)
        await db.commit()
        
        logger.info(f"✅ 멤버 초대 완료: project_id={project_id}, user_id={invited_user.user_id}, email={request.user_email}")
        
        # 9. 기존 이미지 메시지들의 canvas_id 조회 및 새 멤버 레이어 추가
        try:
            from models.canvas import CanvasRoom, CanvasLayer
            from models.message import MessageType
            
            # 프로젝트의 모든 이미지 메시지 조회 (canvas_id가 있는 메시지)
            image_messages_query = select(MessageModel).where(
                and_(
                    MessageModel.project_id == project_id,
                    MessageModel.message_type == MessageType.IMAGE,
                    MessageModel.canvas_id.isnot(None)
                )
            )
            image_messages_result = await db.execute(image_messages_query)
            image_messages = image_messages_result.scalars().all()
            
            logger.info(f"🔍 기존 이미지 메시지 조회: {len(image_messages)}개 발견")
            
            # 각 이미지 메시지의 canvas_id에 대해 새 멤버 레이어 추가
            canvas_ids_processed = set()
            layers_added_count = 0
            
            for msg in image_messages:
                if not msg.canvas_id or msg.canvas_id in canvas_ids_processed:
                    continue
                
                canvas_id = msg.canvas_id
                canvas_ids_processed.add(canvas_id)
                
                # 해당 canvas_id에 이미 새 멤버의 레이어가 있는지 확인
                existing_layer_query = select(CanvasLayer).where(
                    and_(
                        CanvasLayer.canvas_id == canvas_id,
                        CanvasLayer.user_id == invited_user.user_id
                    )
                )
                existing_layer_result = await db.execute(existing_layer_query)
                existing_layer = existing_layer_result.scalar_one_or_none()
                
                if existing_layer:
                    logger.debug(f"⏭️ 레이어 이미 존재: canvas_id={canvas_id}, user_id={invited_user.user_id}")
                    continue
                
                # 새 멤버의 레이어 생성
                layer_name = invited_user.nickname or invited_user.name
                canvas_layer = CanvasLayer(
                    canvas_id=int(canvas_id),
                    user_id=int(invited_user.user_id),
                    layer_name=layer_name,
                    is_visible=True,
                    created_at=datetime.now()
                )
                db.add(canvas_layer)
                layers_added_count += 1
                logger.info(f"✅ CanvasLayer 생성: canvas_id={canvas_id}, user_id={invited_user.user_id}, layer_name={layer_name}")
            
            if layers_added_count > 0:
                await db.commit()
                logger.info(f"✅ 기존 이미지 메시지에 레이어 추가 완료: {layers_added_count}개 레이어 생성 (총 {len(canvas_ids_processed)}개 캔버스)")
            else:
                logger.info(f"ℹ️ 추가할 레이어 없음: 모든 캔버스에 이미 레이어가 존재하거나 이미지 메시지가 없음")
                
        except Exception as e:
            logger.error(f"❌ 기존 이미지 메시지 레이어 추가 실패: {e}")
            import traceback
            logger.error(traceback.format_exc())
            # 레이어 추가 실패는 치명적이지 않으므로 계속 진행
        
        # 10. 시스템 메시지 저장 (사용자가 초대되었습니다)
        try:
            from services.socketio_service import save_system_message
            
            user_name = invited_user.nickname or invited_user.name or "사용자"
            system_message = f"{user_name}님이 초대되었습니다."
            message_id = await save_system_message(project_id, system_message, sender_id=current_user_id)
            if message_id:
                logger.info(f"✅ 시스템 메시지 저장 완료: {system_message}, message_id={message_id}")
            else:
                logger.error(f"❌ 시스템 메시지 저장 실패: {system_message} (message_id=None)")
        except Exception as system_msg_error:
            logger.error(f"❌ 시스템 메시지 저장 실패 (예외 발생): {system_msg_error}")
            import traceback
            logger.error(traceback.format_exc())
        
        # 11. Socket.IO로 실시간 알림 브로드캐스트
        try:
            from services.socketio_service import sio
            # 시스템 메시지 content 생성 (DB 저장 내용과 동일)
            user_name = invited_user.nickname or invited_user.name or "사용자"
            system_content = f"{user_name}님이 초대되었습니다."
            await sio.emit('user_joined_chat', {
                'project_id': project_id,
                'user_id': invited_user.user_id,
                'user_name': invited_user.name,
                'user_nickname': invited_user.nickname,
                'member_count': new_member_count,
                'invited_by': current_user_id,
                'content': system_content,  # DB 저장 내용과 동일
                'timestamp': datetime.now().isoformat()
            }, room=str(project_id))
            logger.info(f"✅ Socket.IO 멤버 초대 알림 브로드캐스트: project_id={project_id}, user_id={invited_user.user_id}")
        except Exception as e:
            logger.error(f"❌ Socket.IO 알림 브로드캐스트 실패: {e}")
            # Socket.IO 실패는 치명적이지 않으므로 계속 진행
        
        # 12. 응답 데이터 구성
        return {
            "status": "success",
            "project_id": project_id,
            "invited_user": {
                "user_id": invited_user.user_id,
                "name": invited_user.name,
                "nickname": invited_user.nickname,
                "email": invited_user.email,
                "profile_image": invited_user.profile_image
            },
            "member_count": new_member_count,
            "layers_added": layers_added_count,
            "message": f"'{invited_user.nickname or invited_user.name}'님이 채팅방에 초대되었습니다."
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 멤버 초대 실패: {e}")
        import traceback
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"멤버 초대 실패: {str(e)}")


@router.post("/projects/{project_id}/transfer-ownership")
async def transfer_ownership(
    project_id: int,
    request: TransferOwnershipRequest,
    current_user_id: int = Depends(get_current_user_id),  # JWT 인증
    db: AsyncSession = Depends(get_db)
):
    """
    그룹 채팅방 방장 권한 위임
    
    Args:
        project_id: 프로젝트 ID (채팅방 ID)
        request: 권한 위임 요청 (new_owner_id)
        current_user_id: JWT 토큰에서 추출한 현재 사용자 ID
        db: 데이터베이스 세션
        
    Returns:
        dict: 권한 위임 결과
    """
    try:
        # 1. 프로젝트 존재 확인
        project_query = select(Project).where(Project.project_id == project_id)
        project_result = await db.execute(project_query)
        project = project_result.scalar_one_or_none()
        
        if not project:
            raise HTTPException(status_code=404, detail="채팅방을 찾을 수 없습니다.")
        
        # 2. 그룹 채팅방인지 확인 (1대1 채팅은 권한 위임 불가)
        if project.is_private:
            raise HTTPException(status_code=403, detail="1대1 채팅방에서는 방장 권한을 위임할 수 없습니다.")
        
        # 3. 현재 사용자가 방장인지 확인
        if project.owner_id != current_user_id:
            raise HTTPException(status_code=403, detail="방장만 권한을 위임할 수 있습니다.")
        
        # 4. 새로운 방장이 현재 방장과 다른지 확인
        if request.new_owner_id == current_user_id:
            raise HTTPException(status_code=400, detail="자기 자신에게는 권한을 위임할 수 없습니다.")
        
        # 5. 새로운 방장이 프로젝트 멤버인지 확인
        new_owner_member_query = select(ProjectMember).where(
            and_(
                ProjectMember.project_id == project_id,
                ProjectMember.user_id == request.new_owner_id
            )
        )
        new_owner_member_result = await db.execute(new_owner_member_query)
        new_owner_member = new_owner_member_result.scalar_one_or_none()
        
        if not new_owner_member:
            raise HTTPException(status_code=404, detail="새로운 방장이 될 사용자가 채팅방의 멤버가 아닙니다.")
        
        # 6. 새로운 방장 사용자 정보 조회
        new_owner_user_query = select(User).where(User.user_id == request.new_owner_id)
        new_owner_user_result = await db.execute(new_owner_user_query)
        new_owner_user = new_owner_user_result.scalar_one_or_none()
        
        if not new_owner_user:
            raise HTTPException(status_code=404, detail="새로운 방장이 될 사용자를 찾을 수 없습니다.")
        
        # 7. 기존 방장의 ProjectMember 조회
        current_owner_member_query = select(ProjectMember).where(
            and_(
                ProjectMember.project_id == project_id,
                ProjectMember.user_id == current_user_id
            )
        )
        current_owner_member_result = await db.execute(current_owner_member_query)
        current_owner_member = current_owner_member_result.scalar_one_or_none()
        
        # 8. Project.owner_id 업데이트
        await db.execute(
            update(Project)
            .where(Project.project_id == project_id)
            .values(owner_id=request.new_owner_id)
        )
        
        # 9. 기존 방장의 role을 MEMBER로 변경
        if current_owner_member:
            await db.execute(
                update(ProjectMember)
                .where(
                    and_(
                        ProjectMember.project_id == project_id,
                        ProjectMember.user_id == current_user_id
                    )
                )
                .values(role=MemberRole.MEMBER)
            )
        
        # 10. 새로운 방장의 role을 OWNER로 변경
        await db.execute(
            update(ProjectMember)
            .where(
                and_(
                    ProjectMember.project_id == project_id,
                    ProjectMember.user_id == request.new_owner_id
                )
            )
            .values(role=MemberRole.OWNER)
        )
        
        await db.commit()
        
        logger.info(f"✅ 방장 권한 위임 완료: project_id={project_id}, 기존 방장={current_user_id}, 새로운 방장={request.new_owner_id}")
        
        # 11. Socket.IO로 실시간 알림 브로드캐스트
        try:
            from services.socketio_service import sio
            
            # 현재 방장 정보 조회
            current_owner_user_query = select(User).where(User.user_id == current_user_id)
            current_owner_user_result = await db.execute(current_owner_user_query)
            current_owner_user = current_owner_user_result.scalar_one_or_none()
            
            # 시스템 메시지 content 생성 (DB 저장 내용과 동일)
            previous_owner_name = current_owner_user.nickname or current_owner_user.name if current_owner_user else "사용자"
            new_owner_name = new_owner_user.nickname or new_owner_user.name or "사용자"
            system_content = f"{previous_owner_name}님이 {new_owner_name}님에게 방장 권한을 위임했습니다."
            
            await sio.emit('ownership_transferred', {
                'project_id': project_id,
                'previous_owner_id': current_user_id,
                'previous_owner_name': current_owner_user.name if current_owner_user else None,
                'previous_owner_nickname': current_owner_user.nickname if current_owner_user else None,
                'new_owner_id': request.new_owner_id,
                'new_owner_name': new_owner_user.name,
                'new_owner_nickname': new_owner_user.nickname,
                'content': system_content,  # DB 저장 내용과 동일
                'timestamp': datetime.now().isoformat()
            }, room=str(project_id))
            logger.info(f"✅ Socket.IO 방장 권한 위임 알림 브로드캐스트: project_id={project_id}")
        except Exception as e:
            logger.error(f"❌ Socket.IO 알림 브로드캐스트 실패: {e}")
            # Socket.IO 실패는 치명적이지 않으므로 계속 진행
        
        # 11. 시스템 메시지 저장 (방장 권한 위임)
        try:
            from services.socketio_service import save_system_message
            
            previous_owner_name = current_owner_user.nickname or current_owner_user.name if current_owner_user else "사용자"
            new_owner_name = new_owner_user.nickname or new_owner_user.name or "사용자"
            system_message = f"{previous_owner_name}님이 {new_owner_name}님에게 방장 권한을 위임했습니다."
            message_id = await save_system_message(project_id, system_message, sender_id=current_user_id)
            if message_id:
                logger.info(f"✅ 시스템 메시지 저장 완료: {system_message}, message_id={message_id}")
            else:
                logger.error(f"❌ 시스템 메시지 저장 실패: {system_message} (message_id=None)")
        except Exception as system_msg_error:
            logger.error(f"❌ 시스템 메시지 저장 실패 (예외 발생): {system_msg_error}")
            import traceback
            logger.error(traceback.format_exc())
        
        # 12. 응답 데이터 구성
        return {
            "status": "success",
            "project_id": project_id,
            "previous_owner": {
                "user_id": current_user_id,
                "name": current_owner_user.name if current_owner_user else None,
                "nickname": current_owner_user.nickname if current_owner_user else None
            },
            "new_owner": {
                "user_id": request.new_owner_id,
                "name": new_owner_user.name,
                "nickname": new_owner_user.nickname,
                "email": new_owner_user.email,
                "profile_image": new_owner_user.profile_image
            },
            "message": f"방장 권한이 '{new_owner_user.nickname or new_owner_user.name}'님에게 위임되었습니다."
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 방장 권한 위임 실패: {e}")
        import traceback
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"방장 권한 위임 실패: {str(e)}")


@router.delete("/projects/{project_id}/members/{user_id}")
async def kick_member(
    project_id: int,
    user_id: int,
    current_user_id: int = Depends(get_current_user_id),  # JWT 인증
    db: AsyncSession = Depends(get_db)
):
    """
    그룹 채팅방에서 멤버 강퇴 (방장만 가능)
    
    Args:
        project_id: 프로젝트 ID (채팅방 ID)
        user_id: 강퇴할 사용자 ID
        current_user_id: JWT 토큰에서 추출한 현재 사용자 ID
        db: 데이터베이스 세션
        
    Returns:
        dict: 강퇴 결과
    """
    try:
        # 1. 프로젝트 존재 확인
        project_query = select(Project).where(Project.project_id == project_id)
        project_result = await db.execute(project_query)
        project = project_result.scalar_one_or_none()
        
        if not project:
            raise HTTPException(status_code=404, detail="채팅방을 찾을 수 없습니다.")
        
        # 2. 그룹 채팅방인지 확인 (1대1 채팅은 강퇴 불가)
        if project.is_private:
            raise HTTPException(status_code=403, detail="1대1 채팅방에서는 멤버를 강퇴할 수 없습니다.")
        
        # 3. 현재 사용자가 방장인지 확인
        if project.owner_id != current_user_id:
            raise HTTPException(status_code=403, detail="방장만 멤버를 강퇴할 수 있습니다.")
        
        # 4. 자기 자신은 강퇴 불가
        if user_id == current_user_id:
            raise HTTPException(status_code=400, detail="자기 자신은 강퇴할 수 없습니다.")
        
        # 5. 강퇴 대상이 프로젝트 멤버인지 확인
        target_member_query = select(ProjectMember).where(
            and_(
                ProjectMember.project_id == project_id,
                ProjectMember.user_id == user_id
            )
        )
        target_member_result = await db.execute(target_member_query)
        target_member = target_member_result.scalar_one_or_none()
        
        if not target_member:
            raise HTTPException(status_code=404, detail="강퇴할 사용자가 채팅방의 멤버가 아닙니다.")
        
        # 6. 강퇴 대상 사용자 정보 조회
        target_user_query = select(User).where(User.user_id == user_id)
        target_user_result = await db.execute(target_user_query)
        target_user = target_user_result.scalar_one_or_none()
        
        if not target_user:
            raise HTTPException(status_code=404, detail="강퇴할 사용자를 찾을 수 없습니다.")
        
        # 7. ProjectMember에서 제거
        from sqlalchemy import delete
        delete_member_query = delete(ProjectMember).where(
            and_(
                ProjectMember.project_id == project_id,
                ProjectMember.user_id == user_id
            )
        )
        await db.execute(delete_member_query)
        await db.commit()
        
        # 8. 프로젝트 멤버 수 업데이트
        remaining_members_query = select(ProjectMember).where(
            ProjectMember.project_id == project_id
        )
        remaining_members_result = await db.execute(remaining_members_query)
        remaining_members = remaining_members_result.scalars().all()
        new_member_count = len(remaining_members)
        
        # 프로젝트 멤버 수 업데이트
        update_project_query = update(Project).where(
            Project.project_id == project_id
        ).values(member_count=new_member_count)
        await db.execute(update_project_query)
        await db.commit()
        
        logger.info(f"✅ 멤버 강퇴 완료: project_id={project_id}, 강퇴된 사용자={user_id}, 남은 멤버 수={new_member_count}")
        
        # 9. 시스템 메시지 저장 (사용자가 강퇴되었습니다)
        try:
            from services.socketio_service import save_system_message
            
            target_user_name = target_user.nickname or target_user.name or "사용자"
            system_message = f"{target_user_name}님이 강퇴되었습니다."
            message_id = await save_system_message(project_id, system_message, sender_id=current_user_id)
            if message_id:
                logger.info(f"✅ 시스템 메시지 저장 완료: {system_message}, message_id={message_id}")
            else:
                logger.error(f"❌ 시스템 메시지 저장 실패: {system_message} (message_id=None)")
        except Exception as system_msg_error:
            logger.error(f"❌ 시스템 메시지 저장 실패 (예외 발생): {system_msg_error}")
            import traceback
            logger.error(traceback.format_exc())
        
        # 10. Socket.IO로 실시간 알림 브로드캐스트
        try:
            from services.socketio_service import sio
            
            # 방장 정보 조회
            owner_user_query = select(User).where(User.user_id == current_user_id)
            owner_user_result = await db.execute(owner_user_query)
            owner_user = owner_user_result.scalar_one_or_none()
            
            # 시스템 메시지 content 생성 (DB 저장 내용과 동일)
            target_user_name = target_user.nickname or target_user.name or "사용자"
            system_content = f"{target_user_name}님이 강퇴되었습니다."
            
            await sio.emit('member_kicked', {
                'project_id': project_id,
                'kicked_user_id': user_id,
                'kicked_user_name': target_user.name,
                'kicked_user_nickname': target_user.nickname,
                'kicked_by_id': current_user_id,
                'kicked_by_name': owner_user.name if owner_user else None,
                'kicked_by_nickname': owner_user.nickname if owner_user else None,
                'member_count': new_member_count,
                'content': system_content,  # DB 저장 내용과 동일
                'timestamp': datetime.now().isoformat()
            }, room=str(project_id))
            logger.info(f"✅ Socket.IO 멤버 강퇴 알림 브로드캐스트: project_id={project_id}, user_id={user_id}")
        except Exception as e:
            logger.error(f"❌ Socket.IO 알림 브로드캐스트 실패: {e}")
            # Socket.IO 실패는 치명적이지 않으므로 계속 진행
        
        # 10. 응답 데이터 구성
        return {
            "status": "success",
            "project_id": project_id,
            "kicked_user": {
                "user_id": user_id,
                "name": target_user.name,
                "nickname": target_user.nickname,
                "email": target_user.email
            },
            "kicked_by": {
                "user_id": current_user_id,
                "name": owner_user.name if owner_user else None,
                "nickname": owner_user.nickname if owner_user else None
            },
            "member_count": new_member_count,
            "message": f"'{target_user.nickname or target_user.name}'님이 채팅방에서 강퇴되었습니다."
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 멤버 강퇴 실패: {e}")
        import traceback
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"멤버 강퇴 실패: {str(e)}")


# ============ 테스트 엔드포인트 (Redis/MySQL 확인용) ============

@router.get("/test/redis/{project_id}")
async def test_get_redis_messages(project_id: int):
    """
    Redis에 저장된 메시지 조회 (테스트용)
    
    Args:
        project_id: 프로젝트 ID
        
    Returns:
        dict: Redis에 저장된 메시지 목록
    """
    try:
        from redis_service import get_redis_service
        
        redis_service = get_redis_service()
        messages = await redis_service.get_recent_messages(project_id)
        
        return {
            "status": "success",
            "project_id": project_id,
            "redis_connected": redis_service.redis_client is not None,
            "messages": messages if messages else [],
            "count": len(messages) if messages else 0
        }
        
    except Exception as e:
        logger.error(f"❌ Redis 메시지 조회 실패: {e}")
        raise HTTPException(status_code=500, detail=f"Redis 메시지 조회 실패: {str(e)}")


@router.get("/test/mysql/{project_id}")
async def test_get_mysql_messages(
    project_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    MySQL에 저장된 메시지 조회 (테스트용)
    
    Args:
        project_id: 프로젝트 ID
        db: 데이터베이스 세션
        
    Returns:
        dict: MySQL에 저장된 메시지 목록
    """
    try:
        # 메시지 조회 (최신순 정렬, 최대 50개)
        query = select(MessageModel).where(
            MessageModel.project_id == project_id,
            MessageModel.is_deleted == False
        ).order_by(desc(MessageModel.created_at)).limit(50)
        
        result = await db.execute(query)
        messages = result.scalars().all()
        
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
            message_list.append(message_data)
        
        return {
            "status": "success",
            "project_id": project_id,
            "messages": message_list,
            "count": len(message_list)
        }
        
    except Exception as e:
        logger.error(f"❌ MySQL 메시지 조회 실패: {e}")
        raise HTTPException(status_code=500, detail=f"MySQL 메시지 조회 실패: {str(e)}")


@router.get("/test/status")
async def test_status():
    """
    테스트 환경 상태 확인
    
    Returns:
        dict: Redis, Kafka, MySQL 연결 상태
    """
    try:
        from redis_service import get_redis_service
        from services.kafka_service import get_kafka_service
        from db.database import AsyncSessionLocal
        from sqlalchemy import text
        
        status = {
            "status": "running",
            "redis": {
                "connected": False,
                "error": None
            },
            "kafka": {
                "connected": False,
                "error": None
            },
            "mysql": {
                "connected": False,
                "error": None
            }
        }
        
        # Redis 상태 확인
        try:
            redis_service = get_redis_service()
            if redis_service.redis_client:
                await redis_service.redis_client.ping()
                status["redis"]["connected"] = True
            else:
                status["redis"]["error"] = "Redis 클라이언트가 연결되지 않았습니다."
        except Exception as e:
            status["redis"]["error"] = str(e)
        
        # Kafka 상태 확인
        try:
            kafka_service = get_kafka_service()
            if kafka_service.producer:
                status["kafka"]["connected"] = True
            else:
                status["kafka"]["error"] = "Kafka Producer가 초기화되지 않았습니다."
        except Exception as e:
            status["kafka"]["error"] = str(e)
        
        # MySQL 상태 확인
        try:
            async with AsyncSessionLocal() as db:
                await db.execute(text("SELECT 1"))
                status["mysql"]["connected"] = True
        except Exception as e:
            status["mysql"]["error"] = str(e)
        
        return status
        
    except Exception as e:
        logger.error(f"❌ 상태 확인 실패: {e}")
        raise HTTPException(status_code=500, detail=f"상태 확인 실패: {str(e)}")


@router.post("/notifications/send")
async def send_notification(
    notification_data: dict,
    db: AsyncSession = Depends(get_db)
):
    """
    알림 전송 API (다른 서비스에서 호출)
    
    Args:
        notification_data: 알림 데이터
            - user_id: 알림을 받을 사용자 ID
            - type: 알림 타입 (FRIEND_REQUEST, SCHEDULE_ENDING)
            - title: 알림 제목
            - content: 알림 내용
            - related_id: 관련 ID (friend_id 또는 schedule_id)
            - notification_id: 알림 ID (선택사항)
    
    Returns:
        dict: 전송 결과
    """
    try:
        user_id = notification_data.get("user_id")
        notification_type = notification_data.get("type")
        title = notification_data.get("title")
        content = notification_data.get("content")
        related_id = notification_data.get("related_id")
        notification_id = notification_data.get("notification_id")
        
        if not user_id:
            raise HTTPException(status_code=400, detail="user_id가 필요합니다")
        
        # Socket.IO로 알림 전송
        notification_payload = {
            "notification_id": notification_id,
            "type": notification_type,
            "title": title,
            "content": content,
            "related_id": related_id,
            "created_at": datetime.now().isoformat(),
            "is_read": False
        }
        
        # 사용자별 Room으로 전송 (user_id를 Room으로 사용)
        await socketio_service.send_notification(str(user_id), notification_payload)
        
        logger.info(f"✅ 알림 전송 완료: user_id={user_id}, type={notification_type}")
        
        return {
            "status": "success",
            "message": "알림이 전송되었습니다",
            "user_id": user_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 알림 전송 실패: {e}")
        raise HTTPException(status_code=500, detail=f"알림 전송 실패: {str(e)}")


@router.get("/notifications")
async def get_notifications(
    limit: int = Query(50, ge=1, le=100, description="조회할 최대 개수"),
    offset: int = Query(0, ge=0, description="건너뛸 개수"),
    is_read: Optional[bool] = Query(None, description="읽음 여부 필터 (None이면 전체)"),
    db: AsyncSession = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id)
):
    """
    알림 목록 조회
    
    Args:
        limit: 조회할 최대 개수
        offset: 건너뛸 개수
        is_read: 읽음 여부 필터
        db: 데이터베이스 세션
        current_user_id: 현재 사용자 ID (JWT에서 추출)
        
    Returns:
        dict: 알림 목록 및 통계
    """
    try:
        logger.info(f"📋 [알림 조회] user_id={current_user_id}, limit={limit}, offset={offset}, is_read={is_read}")
        
        # 알림 조회 쿼리 구성
        query = select(Notification).where(Notification.user_id == current_user_id)
        
        # 읽음 여부 필터
        if is_read is not None:
            query = query.where(Notification.is_read == is_read)
        
        # 전체 개수 조회
        count_query = select(func.count(Notification.notification_id)).where(Notification.user_id == current_user_id)
        if is_read is not None:
            count_query = count_query.where(Notification.is_read == is_read)
        
        total_result = await db.execute(count_query)
        total_count = total_result.scalar()
        
        # 읽지 않은 알림 개수 조회
        unread_count_query = select(func.count(Notification.notification_id)).where(
            and_(
                Notification.user_id == current_user_id,
                Notification.is_read == False
            )
        )
        unread_result = await db.execute(unread_count_query)
        unread_count = unread_result.scalar()
        
        # 알림 목록 조회 (정렬 및 페이징)
        query = query.order_by(Notification.created_at.desc()).limit(limit).offset(offset)
        result = await db.execute(query)
        notifications = result.scalars().all()
        
        # ORM 객체를 딕셔너리로 변환
        notification_list = []
        for notif in notifications:
            notification_list.append({
                "notification_id": notif.notification_id,
                "user_id": notif.user_id,
                "type": notif.type.value if notif.type else None,
                "title": notif.title,
                "content": notif.content,
                "related_id": notif.related_id,
                "is_read": notif.is_read,
                "created_at": notif.created_at.isoformat() if notif.created_at else None,
            })
        
        logger.info(f"✅ [알림 조회] user_id={current_user_id}, 전체 {total_count}개, 읽지 않음 {unread_count}개, 반환 {len(notification_list)}개")
        
        return {
            "notifications": notification_list,
            "total_count": total_count,
            "unread_count": unread_count,
            "limit": limit,
            "offset": offset
        }
        
    except Exception as e:
        logger.error(f"❌ [알림 조회] 실패: user_id={current_user_id}, error={e}")
        import traceback
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"알림 조회 실패: {str(e)}")


@router.patch("/notifications/{notification_id}/read")
async def mark_notification_as_read(
    notification_id: int,
    db: AsyncSession = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id)
):
    """
    알림 읽음 처리
    
    Args:
        notification_id: 알림 ID
        db: 데이터베이스 세션
        current_user_id: 현재 사용자 ID (JWT에서 추출)
        
    Returns:
        dict: 처리 결과
    """
    try:
        logger.info(f"📖 [알림 읽음 처리] user_id={current_user_id}, notification_id={notification_id}")
        
        # 알림 조회 및 소유자 확인
        query = select(Notification).where(
            and_(
                Notification.notification_id == notification_id,
                Notification.user_id == current_user_id
            )
        )
        result = await db.execute(query)
        notification = result.scalar_one_or_none()
        
        if not notification:
            raise HTTPException(status_code=404, detail="알림을 찾을 수 없습니다")
        
        # 이미 읽음 처리된 경우
        if notification.is_read:
            logger.info(f"ℹ️ [알림 읽음 처리] 이미 읽음 처리됨: notification_id={notification_id}")
            return {
                "message": "이미 읽음 처리된 알림입니다",
                "notification_id": notification_id,
                "is_read": True
            }
        
        # 읽음 처리
        notification.is_read = True
        await db.commit()
        await db.refresh(notification)
        
        logger.info(f"✅ [알림 읽음 처리] 성공: notification_id={notification_id}")
        
        return {
            "message": "알림이 읽음 처리되었습니다",
            "notification_id": notification_id,
            "is_read": True
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ [알림 읽음 처리] 실패: notification_id={notification_id}, error={e}")
        await db.rollback()
        import traceback
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"알림 읽음 처리 실패: {str(e)}")


@router.patch("/notifications/read-all")
async def mark_all_notifications_as_read(
    db: AsyncSession = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id)
):
    """
    전체 알림 읽음 처리
    
    Args:
        db: 데이터베이스 세션
        current_user_id: 현재 사용자 ID (JWT에서 추출)
        
    Returns:
        dict: 처리 결과
    """
    try:
        logger.info(f"📖 [전체 알림 읽음 처리] user_id={current_user_id}")
        
        # 읽지 않은 알림 모두 읽음 처리
        update_stmt = update(Notification).where(
            and_(
                Notification.user_id == current_user_id,
                Notification.is_read == False
            )
        ).values(is_read=True)
        
        result = await db.execute(update_stmt)
        await db.commit()
        
        updated_count = result.rowcount
        
        logger.info(f"✅ [전체 알림 읽음 처리] 성공: user_id={current_user_id}, {updated_count}개 처리")
        
        return {
            "message": f"{updated_count}개의 알림이 읽음 처리되었습니다",
            "updated_count": updated_count
        }
        
    except Exception as e:
        logger.error(f"❌ [전체 알림 읽음 처리] 실패: user_id={current_user_id}, error={e}")
        await db.rollback()
        import traceback
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"전체 알림 읽음 처리 실패: {str(e)}")


@router.post("/users/{user_id}/cleanup")
async def cleanup_user_data(
    user_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    회원 탈퇴 시 사용자 데이터 정리 (내부 서비스용 API)
    
    처리 항목:
    1. Redis 정리: unread_count 키 삭제
    2. 알림 삭제: 해당 사용자의 모든 알림 삭제
    3. Socket.IO 연결 해제: 해당 사용자의 모든 세션 disconnect
    
    Args:
        user_id: 탈퇴한 사용자 ID
        db: 데이터베이스 세션
        
    Returns:
        dict: 정리 결과
    """
    try:
        logger.info(f"🧹 [사용자 데이터 정리] 시작: user_id={user_id}")
        
        # 1. Redis 정리: unread_count 키 삭제
        redis_cleaned = False
        try:
            from redis_service import get_redis_service
            redis_service = get_redis_service()
            
            if redis_service.redis_client:
                # 패턴 매칭으로 모든 unread_count 키 찾기
                # 키 패턴: user:{user_id}:project:*:unread_count
                pattern = f"user:{user_id}:project:*:unread_count"
                
                # SCAN을 사용하여 키 찾기 (KEYS는 프로덕션에서 비권장)
                keys_to_delete = []
                cursor = 0
                
                while True:
                    cursor, keys = await redis_service.redis_client.scan(
                        cursor=cursor,
                        match=pattern,
                        count=100
                    )
                    keys_to_delete.extend(keys)
                    
                    if cursor == 0:
                        break
                
                # 키 삭제
                if keys_to_delete:
                    deleted_count = await redis_service.redis_client.delete(*keys_to_delete)
                    logger.info(f"🗑️ [Redis 정리] unread_count 키 삭제: user_id={user_id}, {deleted_count}개 키 삭제")
                    redis_cleaned = True
                else:
                    logger.info(f"ℹ️ [Redis 정리] 삭제할 unread_count 키 없음: user_id={user_id}")
                    redis_cleaned = True
            else:
                logger.warning(f"⚠️ [Redis 정리] Redis 클라이언트가 없습니다: user_id={user_id}")
        except Exception as e:
            logger.error(f"❌ [Redis 정리] 실패: user_id={user_id}, error={e}")
            import traceback
            logger.error(traceback.format_exc())
        
        # 2. 알림 삭제: 해당 사용자의 모든 알림 삭제
        notifications_deleted = False
        deleted_notifications_count = 0
        try:
            delete_notifications_query = delete(Notification).where(
                Notification.user_id == user_id
            )
            result = await db.execute(delete_notifications_query)
            await db.commit()
            deleted_notifications_count = result.rowcount
            logger.info(f"🗑️ [알림 삭제] 완료: user_id={user_id}, {deleted_notifications_count}개 알림 삭제")
            notifications_deleted = True
        except Exception as e:
            await db.rollback()
            logger.error(f"❌ [알림 삭제] 실패: user_id={user_id}, error={e}")
            import traceback
            logger.error(traceback.format_exc())
        
        # 3. Socket.IO 연결 해제: 해당 사용자의 모든 세션 disconnect
        socketio_disconnected = False
        disconnected_sessions = []
        try:
            # connected_users에서 해당 user_id를 가진 모든 세션 찾기
            sids_to_disconnect = []
            for sid, user_info in socketio_service.connected_users.items():
                if user_info.get('user_id') == user_id:
                    sids_to_disconnect.append(sid)
            
            # 각 세션 disconnect
            for sid in sids_to_disconnect:
                try:
                    # 사용자가 속한 모든 방에서 제거
                    if sid in socketio_service.connected_users:
                        user_rooms = socketio_service.connected_users[sid].get('rooms', [])
                        for room in user_rooms:
                            await socketio_service.leave_room(sid, room)
                        
                        # user_id 룸에서도 제거 (알림 수신용)
                        user_room = f"user_{user_id}"
                        if user_room in user_rooms:
                            await socketio_service.leave_room(sid, user_room)
                        
                        # 연결된 사용자 목록에서 제거
                        del socketio_service.connected_users[sid]
                    
                    # Socket.IO disconnect 이벤트 발생
                    await sio.disconnect(sid)
                    disconnected_sessions.append(sid)
                    logger.debug(f"🔌 [Socket.IO] 세션 disconnect: sid={sid}, user_id={user_id}")
                except Exception as e:
                    logger.warning(f"⚠️ [Socket.IO] 세션 disconnect 실패: sid={sid}, user_id={user_id}, error={e}")
            
            if disconnected_sessions:
                logger.info(f"🔌 [Socket.IO] 연결 해제 완료: user_id={user_id}, {len(disconnected_sessions)}개 세션")
                socketio_disconnected = True
            else:
                logger.info(f"ℹ️ [Socket.IO] 연결된 세션 없음: user_id={user_id}")
                socketio_disconnected = True
        except Exception as e:
            logger.error(f"❌ [Socket.IO] 연결 해제 실패: user_id={user_id}, error={e}")
            import traceback
            logger.error(traceback.format_exc())
        
        logger.info(f"✅ [사용자 데이터 정리] 완료: user_id={user_id}, Redis={redis_cleaned}, 알림={notifications_deleted}, Socket.IO={socketio_disconnected}")
        
        return {
            "status": "success",
            "user_id": user_id,
            "redis_cleaned": redis_cleaned,
            "notifications_deleted": notifications_deleted,
            "deleted_notifications_count": deleted_notifications_count,
            "socketio_disconnected": socketio_disconnected,
            "disconnected_sessions_count": len(disconnected_sessions)
        }
        
    except Exception as e:
        logger.error(f"❌ [사용자 데이터 정리] 전체 실패: user_id={user_id}, error={e}")
        import traceback
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"사용자 데이터 정리 실패: {str(e)}")
