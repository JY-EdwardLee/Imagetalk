from typing import List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session
from fastapi import Depends

from db.connection import get_db
from model.bookmark import Bookmark


class BookmarkRepository:
    def __init__(self, session: AsyncSession = Depends(get_db)):
        self.session = session

    async def get_bookmarks_by_user_id(self, user_id: int) -> List[Bookmark]:
        stmt = select(Bookmark).where(Bookmark.user_id == user_id)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
