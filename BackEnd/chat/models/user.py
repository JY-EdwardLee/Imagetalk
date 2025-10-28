"""
사용자 관련 SQLAlchemy 모델
"""

from sqlalchemy import Column, Integer, BigInteger, String, Boolean, DateTime, Enum as SQLEnum
from sqlalchemy.sql import func
from chat.db.database import Base
import enum


class SocialProvider(str, enum.Enum):
    GOOGLE = 'google'
    KAKAO = 'kakao'
    NAVER = 'naver'


class User(Base):
    """사용자 모델"""
    __tablename__ = "users"
    
    user_id = Column(BigInteger, primary_key=True, autoincrement=True)
    email = Column(String(100), nullable=False, unique=True)
    name = Column(String(50), nullable=False)
    nickname = Column(String(50), nullable=False)
    language = Column(String(50), nullable=False)
    profile_image = Column(String(255), nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    social_provider = Column(SQLEnum(SocialProvider), nullable=False)
    is_deleted = Column(Boolean, default=False)


class UserToken(Base):
    """사용자 토큰 모델"""
    __tablename__ = "user_token"
    
    user_token_id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=False)
    refresh_token = Column(String(512), nullable=False)
    expired_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, server_default=func.now())


class FriendStatus(str, enum.Enum):
    PENDING = 'PENDING'
    ACCEPTED = 'ACCEPTED'
    REJECTED = 'REJECTED'
    BLOCKED = 'BLOCKED'


class Friend(Base):
    """친구 관계 모델"""
    __tablename__ = "friends"
    
    friend_id = Column(BigInteger, primary_key=True, autoincrement=True)
    requester_id = Column(BigInteger, nullable=False)
    receiver_id = Column(BigInteger, nullable=False)
    status = Column(SQLEnum(FriendStatus), default=FriendStatus.PENDING)
    created_at = Column(DateTime, server_default=func.now())
