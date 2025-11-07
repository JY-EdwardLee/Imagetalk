from typing import List

from sqlalchemy import select
from sqlalchemy.orm import Session
from fastapi import Depends

from db.connection import get_db
from model.bookmark import Bookmark


class BookmarkRepository:
    def __init__(self, session: Session = Depends(get_db)):
        self.session = session

    def get_bookmarks_by_user_id(self, user_id: int) -> List[Bookmark]:
        return list(self.session.scalars(select(Bookmark).where(Bookmark.user_id == user_id)).all())
