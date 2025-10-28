"""
이미지 메시지 처리 로직
======================

이미지 메시지가 전송될 때 자동으로 캔버스를 생성하고,
프로젝트 멤버별로 레이어를 생성하는 로직입니다.
"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from chat.db.database import AsyncSessionLocal
from chat.models.canvas import MediaFile, CanvasRoom, CanvasLayer
from chat.models.project import ProjectMember
from chat.models.message import Message as MessageModel
from chat.models.user import User
import logging

logger = logging.getLogger(__name__)


async def handle_image_message(message_data: dict) -> int:
    """
    이미지 메시지 처리 시 자동으로 캔버스 생성
    
    Args:
        message_data: 메시지 데이터
            {
                "user_id": int,
                "project_id": int,
                "content": str,  # 이미지 URL
                "message_type": "IMAGE"
            }
    
    Returns:
        int: 생성된 canvas_id (실패 시 None)
    """
    try:
        user_id = message_data.get("user_id")
        project_id = message_data.get("project_id")
        image_url = message_data.get("content")  # 이미지 URL
        
        if not all([user_id, project_id, image_url]):
            logger.warning(f"⚠️ 이미지 메시지 필수 데이터 누락: {message_data}")
            return None
        
        # DB 세션 생성
        async with AsyncSessionLocal() as db:
            try:
                # 1. MediaFile 저장
                media_file = MediaFile(
                    project_id=project_id,
                    message_id=None,  # 나중에 업데이트
                    uploader_id=user_id,
                    file_name=f"image_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg",
                    file_url=image_url,
                    version=1
                )
                
                db.add(media_file)
                await db.commit()
                await db.refresh(media_file)
                
                logger.info(f"✅ MediaFile 저장 완료: media_id={media_file.media_id}")
                
                # 2. CanvasRoom 생성
                canvas_room = CanvasRoom(
                    media_id=media_file.media_id,
                    project_id=project_id,
                    creator_id=user_id,
                    title=f"Canvas for Image {media_file.media_id}",
                    is_active=True
                )
                
                db.add(canvas_room)
                await db.commit()
                await db.refresh(canvas_room)
                
                logger.info(f"✅ CanvasRoom 생성 완료: canvas_id={canvas_room.canvas_id}")
                
                # 3. 프로젝트 멤버 조회
                members_query = select(ProjectMember).where(
                    ProjectMember.project_id == project_id
                )
                members_result = await db.execute(members_query)
                members = members_result.scalars().all()
                
                # 4. 각 멤버별로 CanvasLayer 생성
                for member in members:
                    # 사용자 정보 조회
                    user_query = select(User).where(User.user_id == member.user_id)
                    user_result = await db.execute(user_query)
                    user = user_result.scalar_one_or_none()
                    
                    if user:
                        layer_name = f"{user.name}'s Layer"
                    else:
                        layer_name = f"User {member.user_id}'s Layer"
                    
                    canvas_layer = CanvasLayer(
                        canvas_id=canvas_room.canvas_id,
                        user_id=member.user_id,
                        layer_name=layer_name,
                        is_visible=True
                    )
                    
                    db.add(canvas_layer)
                
                await db.commit()
                
                logger.info(f"✅ CanvasLayer 생성 완료: {len(members)}개 레이어")
                
                # 5. Messages 테이블에 canvas_id 업데이트
                # (이 부분은 Kafka Consumer에서 처리될 예정)
                
                return canvas_room.canvas_id
                
            except Exception as e:
                await db.rollback()
                logger.error(f"❌ 이미지 메시지 처리 중 DB 오류: {e}")
                raise
                
    except Exception as e:
        logger.error(f"❌ 이미지 메시지 처리 실패: {e}")
        return None


async def update_message_canvas_id(message_id: int, canvas_id: int):
    """
    Messages 테이블에 canvas_id 업데이트
    
    Args:
        message_id: 메시지 ID
        canvas_id: 캔버스 ID
    """
    try:
        async with AsyncSessionLocal() as db:
            # 메시지 조회
            message_query = select(MessageModel).where(MessageModel.message_id == message_id)
            message_result = await db.execute(message_query)
            message = message_result.scalar_one_or_none()
            
            if message:
                message.canvas_id = canvas_id
                await db.commit()
                logger.info(f"✅ Messages 테이블 canvas_id 업데이트: message_id={message_id}, canvas_id={canvas_id}")
            else:
                logger.warning(f"⚠️ 메시지를 찾을 수 없음: message_id={message_id}")
                
    except Exception as e:
        logger.error(f"❌ Messages 테이블 업데이트 실패: {e}")


from datetime import datetime
