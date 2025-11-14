import enum

from sqlalchemy.orm import declarative_base, Mapped, mapped_column, relationship
from sqlalchemy import Integer, String, Column, DateTime, ForeignKey, func, BigInteger, Enum, Boolean

from request import BookmarkCreateRequest

Base = declarative_base()

class Bookmark(Base):
    __tablename__ = "bookmarks"

    bookmark_id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.user_id"))
    media_id = Column(BigInteger, ForeignKey("media_file.id"))
    created_at = Column(DateTime, default=func.now())

    # @classmethod
    # def create(cls, media_id: int, user_id: int) -> "Bookmark":
    #     return cls(media_id=media_id, user_id=user_id)

    @classmethod
    def create(cls, request: BookmarkCreateRequest) -> "Bookmark":
        return cls(media_id=request.media_id, user_id=request.user_id,)
