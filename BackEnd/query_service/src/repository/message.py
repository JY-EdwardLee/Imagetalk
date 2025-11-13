from datetime import datetime
from operator import or_, and_
from typing import Any, List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import Depends
from sqlalchemy.orm import selectinload

from db.connection import get_db
from model.media import MediaFile
from model.message import Message


class MessageRepository:
    def __init__(self, session: AsyncSession = Depends(get_db)):
        self.session = session

    async def get_message_by_message_id(self, message_id: int) -> Message:
        return await self.session.scalar(select(Message).where(Message.message_id == message_id))

    async def get_message_user_media_by_message_id(self, message_id: int) -> Message:
        stmt = (
            select(Message)
            .options(selectinload(Message.media).selectinload(MediaFile.canvas), selectinload(Message.user))
            .where(Message.message_id == message_id)
        )
        result = await self.session.execute(stmt)
        return result.scalars().unique().first()

    async def get_last_message_by_message_project_id(self, project_id: int) -> Message | None:
        stmt = select(Message).where(Message.project_id == project_id).order_by(Message.created_at.desc()).limit(1)
        result = await self.session.execute(stmt)
               # 결과에서 행의 첫번째 컬럼들을 고른 다음 가장 첫번째 것 선택
        return result.scalars().first()

    async def get_messages_by_project_id_and_cursor(self, cursor_message_id: int, cursor_created_at: datetime, project_id: int, limit: int) -> List[Message]:
        stmt = (
            select(Message)
            .options(selectinload(Message.user), selectinload(Message.media).selectinload(MediaFile.canvas))
            .where(
                and_(
                    Message.project_id == project_id,
                    or_(
                        Message.created_at < cursor_created_at,
                        and_(
                        Message.created_at == cursor_created_at,
                            Message.message_id < cursor_message_id
                        )
                    )
                )
            )
            .order_by(Message.created_at.desc(), Message.message_id.desc()).limit(limit)
        )

        result = await self.session.execute(stmt)
        result = list(result.scalars().all())
        result.reverse()

        return result

    async def get_messages_by_project_id_init(self, project_id: int, limit:int) -> List[Message]:
        stmt = (select(Message).options(selectinload(Message.user), selectinload(Message.media).selectinload(MediaFile.canvas)).where(Message.project_id == project_id).
                                      order_by(Message.created_at.desc(), Message.message_id.desc()).limit(limit))

        result = await self.session.execute(stmt)
        result = list(result.scalars().all())
        result.reverse()

        return result




