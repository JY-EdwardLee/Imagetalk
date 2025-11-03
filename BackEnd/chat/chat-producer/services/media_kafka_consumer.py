"""
media-producer 토픽 소비자
=========================

media-producer가 발행한 파일 저장 메타데이터를 수신하여
chat-producer DB에 MediaFile을 저장하고 CanvasRoom/Layer를 생성한 뒤,
프로젝트 방에 최종 이미지 메시지를 브로드캐스트합니다.
"""

import asyncio
import json
import logging
from typing import Any, Dict

from kafka import KafkaConsumer

from core.kafka_config import KAFKA_BROKER_URL, KAFKA_TOPIC_MEDIA
from db.database import AsyncSessionLocal
from sqlalchemy import select
from models.canvas import MediaFile as ChatMediaFile, CanvasRoom, CanvasLayer
from models.project import ProjectMember
from models.user import User
from services.socketio_service import socketio_service, sio

logger = logging.getLogger(__name__)


def _json_deserializer(message):
    if message is None:
        return None
    try:
        if isinstance(message, (bytes, bytearray)):
            return json.loads(message.decode('utf-8'))
        if isinstance(message, str):
            return json.loads(message)
        return message
    except Exception:
        return None


async def _handle_media_message(payload: Dict[str, Any]):
    """
    수신 페이로드 예시:
    {
      "message": {
        "file_id": "uuid",
        "project_id": 1,
        "message_id": 0,
        "uploader_id": 45,
        "tag": "chat-image",
        "file_name": "...",
        "file_url": "/media/45/uuid.png",
        "version": 1,
        "file_created_at": "...",
        "file_updated_at": "..."
      }
    }
    """
    message = (payload or {}).get("message") or {}
    project_id = int(message.get("project_id")) if message.get("project_id") is not None else None
    uploader_id = int(message.get("uploader_id")) if message.get("uploader_id") is not None else None
    file_name = message.get("file_name") or "unknown"
    file_url = message.get("file_url") or ""
    version = int(message.get("version") or 1)
    tag = message.get("tag") or None

    if not all([project_id, uploader_id, file_url]):
        logger.warning(f"미디어 메시지 필수값 누락: {message}")
        return

    async with AsyncSessionLocal() as session:
        try:
            # 1) chat-producer DB에 MediaFile 저장 (로컬 레퍼런스용)
            media_row = ChatMediaFile(
                project_id=project_id,
                message_id=message.get("message_id"),
                uploader_id=uploader_id,
                file_name=file_name,
                file_url=file_url,
                version=version,
                tag=tag
            )
            session.add(media_row)
            await session.commit()
            await session.refresh(media_row)

            # 2) CanvasRoom 생성
            canvas = CanvasRoom(
                media_id=media_row.id,
                project_id=project_id,
                creator_id=uploader_id
            )
            session.add(canvas)
            await session.commit()
            await session.refresh(canvas)

            # 3) 프로젝트 멤버별 CanvasLayer 생성
            members_result = await session.execute(
                select(ProjectMember).where(ProjectMember.project_id == project_id)
            )
            members = members_result.scalars().all()

            for member in members:
                # 유저명 조회(옵션)
                user_result = await session.execute(select(User).where(User.user_id == member.user_id))
                user = user_result.scalar_one_or_none()
                layer_name = f"{(user and user.name) or 'User'} {member.user_id}'s Layer"
                session.add(CanvasLayer(
                    canvas_id=canvas.canvas_id,
                    user_id=member.user_id,
                    layer_name=layer_name,
                    is_visible=True
                ))

            await session.commit()

            # 4) 프로젝트 방에 최종 이미지 메시지 브로드캐스트
            final_message = {
                "type": "message",
                "user_id": uploader_id,
                "room_id": str(project_id),
                "content": file_url,
                "message_type": "IMAGE",
                "canvas_id": canvas.canvas_id,
                "timestamp": asyncio.get_running_loop().time()
            }
            await sio.emit('chat_message', final_message, room=str(project_id))

            logger.info(f"이미지 메시지 브로드캐스트 완료: project_id={project_id}, canvas_id={canvas.canvas_id}")

        except Exception as e:
            await session.rollback()
            logger.error(f"미디어 메시지 처리 실패: {e}")
            raise


async def run_media_consumer():
    """미디어 토픽 소비 루프(스레드 기반 Kafka 폴링을 비동기 래핑)."""
    def _consume_sync():
        consumer = KafkaConsumer(
            KAFKA_TOPIC_MEDIA,
            bootstrap_servers=KAFKA_BROKER_URL,
            auto_offset_reset='earliest',
            enable_auto_commit=True,
            value_deserializer=_json_deserializer,
            client_id='chat_producer_media_consumer',
            group_id='chat_producer_media_group'
        )
        for record in consumer:
            payload = record.value
            if payload is None:
                continue
            fut = asyncio.run_coroutine_threadsafe(_handle_media_message(payload), asyncio.get_event_loop())
            try:
                fut.result()
            except Exception:
                logger.exception("미디어 메시지 처리 중 예외")

    loop = asyncio.get_running_loop()
    await loop.run_in_executor(None, _consume_sync)



