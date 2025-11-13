from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session
from fastapi import Depends

from db.connection import get_db
from model.friend import Friend


class FriendRepository:
    def __init__(self, session: AsyncSession = Depends(get_db)):
        self.session = session

    async def get_friend_by_friend_id(self, friend_id: int) -> Friend:
        return await self.session.scalar(select(Friend).where(Friend.friend_id == friend_id))