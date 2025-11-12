from sqlalchemy import Column, ForeignKey, BigInteger, func, DateTime, Text
from sqlalchemy.orm import relationship

from .base import Base

class Bookmark(Base):
    __tablename__ = "bookmarks"

    bookmark_id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.user_id"))
    media_id = Column(BigInteger, ForeignKey("media_file.id"))
    created_at = Column(DateTime, default=func.now())

    media = relationship("MediaFile", backref="bookmarks", lazy="joined")
