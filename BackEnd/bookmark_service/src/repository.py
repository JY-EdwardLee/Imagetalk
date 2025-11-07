from msilib.schema import Media

from sqlalchemy.orm.session import Session
from fastapi import Depends
from sqlalchemy.sql.expression import delete

from connection import get_db
from model import Bookmark, User, MediaFile


class BookmarkRepository:
    def __init__(self, session: Session = Depends(get_db)):
        self.session = session

    def create_bookmark(self, bookmark: Bookmark) -> Bookmark:
        self.session.add(instance=bookmark)
        self.session.commit()
        self.session.refresh(instance=bookmark)
        return bookmark

    def get_user_by_user_id(self, user_id) -> User:
        return self.session.query(User).filter(User.user_id==user_id).first()

    def get_media_by_media_id(self, media_id) -> MediaFile:
        return self.session.query(MediaFile).filter(MediaFile.media_id==media_id).first()

    def delete_bookmark_by_bookmark_id(self, bookmark_id) -> None:
        self.session.execute(delete(Bookmark).where(Bookmark.bookmark_id==bookmark_id))
        self.session.commit()

