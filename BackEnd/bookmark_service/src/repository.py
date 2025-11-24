from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.expression import delete

from connection import get_db
from model import Bookmark


class BookmarkRepository:
    def __init__(self, session: AsyncSession = Depends(get_db)):
        self.session = session

    async def create_bookmark(self, bookmark: Bookmark) -> Bookmark:
        self.session.add(instance=bookmark)
        await self.session.commit()
        await self.session.refresh(instance=bookmark)
        return bookmark


    async def delete_bookmark_by_bookmark_id(self, bookmark_id) -> None:
        stmt = delete(Bookmark).where(Bookmark.bookmark_id==bookmark_id)
        await self.session.execute(stmt)
        await self.session.commit()

    async def delete_bookmarks_by_user_id(self, user_id) -> None:
        stmt = (
            delete(Bookmark).where(Bookmark.user_id==user_id)
        )
        await self.session.execute(stmt)
        await self.session.commit()


