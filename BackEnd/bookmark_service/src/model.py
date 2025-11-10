import enum

from sqlalchemy.orm import declarative_base, Mapped, mapped_column, relationship
from sqlalchemy import Integer, String, Column, DateTime, ForeignKey, func, BigInteger, Enum, Boolean

from .request import BookmarkCreateRequest

Base = declarative_base()

class MediaFile(Base):
    __tablename__ = "media_file"
    media_id: Mapped[int] = mapped_column("id", Integer, primary_key=True, index=True)
    project_id: Mapped[int] = mapped_column(Integer, nullable=False)
    message_id: Mapped[int] = mapped_column(Integer, nullable=False)
    uploader_id: Mapped[int] = mapped_column(Integer, nullable=False)
    file_name: Mapped[String] = mapped_column(String(255), nullable=False)
    file_url: Mapped[String] = mapped_column(String(255), nullable=False)
    tag: Mapped[String] = mapped_column(String(255), nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[DateTime] = mapped_column(DateTime, nullable=False, default=func.now())
    updated_at: Mapped[DateTime] = mapped_column(DateTime, nullable=False, default=func.now(), onupdate=func.now())



class SocialProvider(str, enum.Enum):
    """소셜 로그인 제공자"""
    google = "google"
    kakao = "kakao"
    naver = "naver"

class User(Base):
    """사용자 모델"""

    __tablename__ = "users"

    user_id = Column(BigInteger, primary_key=True, autoincrement=True)
    email = Column(String(100), nullable=False, unique=True)
    name = Column(String(50), nullable=False)
    nickname = Column(String(50), nullable=False)
    language = Column(String(50), nullable=False)
    profile_image = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    social_provider = Column(Enum(SocialProvider), nullable=False)
    social_id = Column(String(100), nullable=False)  # 소셜 제공자의 고유 ID
    is_deleted = Column(Boolean, default=False)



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
