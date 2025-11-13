"""
SQLAlchemy ORM 모델
"""

from sqlalchemy import Column, BigInteger, String, DateTime, Boolean, Enum, ForeignKey, UniqueConstraint, Text, Index, Integer
from sqlalchemy.sql import func
from sqlalchemy.ext.declarative import declarative_base
import enum

# Base 클래스
Base = declarative_base()

class SocialProvider(str, enum.Enum):
    """소셜 로그인 제공자"""
    google = "google"
    kakao = "kakao"
    naver = "naver"


class FriendStatus(str, enum.Enum):
    """친구 요청 상태"""
    PENDING = "PENDING"
    ACCEPTED = "ACCEPTED"


class NotificationType(str, enum.Enum):
    """알림 타입"""
    FRIEND_REQUEST = "FRIEND_REQUEST"
    FRIEND_REQUEST_ACCEPTED = "FRIEND_REQUEST_ACCEPTED"
    SCHEDULE_ENDING = "SCHEDULE_ENDING"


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
    
    # social_provider + social_id 조합을 unique constraint로 설정
    __table_args__ = (
        UniqueConstraint('social_provider', 'social_id', name='unique_social_account'),
    )
    
    def __repr__(self):
        return f"<User(user_id={self.user_id}, email={self.email}, nickname={self.nickname})>"
    
    def to_dict(self):
        """모델을 딕셔너리로 변환"""
        return {
            "user_id": self.user_id,
            "email": self.email,
            "name": self.name,
            "nickname": self.nickname,
            "language": self.language,
            "profile_image": self.profile_image,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "social_provider": self.social_provider.value if self.social_provider else None,
            "social_id": self.social_id,
            "is_deleted": self.is_deleted
        }


class Friend(Base):
    """친구 관계 모델"""
    
    __tablename__ = "friends"
    
    friend_id = Column(BigInteger, primary_key=True, autoincrement=True)
    requester_id = Column(BigInteger, ForeignKey('users.user_id', ondelete='CASCADE'), nullable=False)
    receiver_id = Column(BigInteger, ForeignKey('users.user_id', ondelete='CASCADE'), nullable=False)
    status = Column(Enum(FriendStatus), default=FriendStatus.PENDING, nullable=False)
    created_at = Column(DateTime, default=func.now())
    
    # 중복 친구 요청 방지
    __table_args__ = (
        UniqueConstraint('requester_id', 'receiver_id', name='unique_friend'),
    )
    
    def __repr__(self):
        return f"<Friend(friend_id={self.friend_id}, requester_id={self.requester_id}, receiver_id={self.receiver_id}, status={self.status})>"
    
    def to_dict(self):
        """모델을 딕셔너리로 변환"""
        return {
            "friend_id": self.friend_id,
            "requester_id": self.requester_id,
            "receiver_id": self.receiver_id,
            "status": self.status.value if self.status else None,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


class UserToken(Base):
    """사용자 토큰 모델 (Refresh Token 저장)"""
    
    __tablename__ = "user_token"
    
    user_token_id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey('users.user_id', ondelete='CASCADE'), nullable=False)
    refresh_token = Column(String(500), nullable=False, unique=True)
    expired_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=func.now())
    
    def __repr__(self):
        return f"<UserToken(user_token_id={self.user_token_id}, user_id={self.user_id})>"
    
    def to_dict(self):
        """모델을 딕셔너리로 변환"""
        return {
            "user_token_id": self.user_token_id,
            "user_id": self.user_id,
            "refresh_token": self.refresh_token,
            "expired_at": self.expired_at.isoformat() if self.expired_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


class Notification(Base):
    """알림 모델"""
    
    __tablename__ = "notifications"
    
    notification_id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey('users.user_id', ondelete='CASCADE'), nullable=False, index=True)
    type = Column(Enum(NotificationType), nullable=False)
    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=True)
    related_id = Column(BigInteger, nullable=True)  # friend_id 또는 기타 관련 ID
    is_read = Column(Boolean, default=False, nullable=False, index=True)
    created_at = Column(DateTime, default=func.now(), nullable=False, index=True)
    
    # 인덱스 설정
    __table_args__ = (
        Index('idx_user_read', 'user_id', 'is_read'),
        Index('idx_user_created', 'user_id', 'created_at'),
    )
    
    def __repr__(self):
        return f"<Notification(notification_id={self.notification_id}, user_id={self.user_id}, type={self.type}, is_read={self.is_read})>"
    
    def to_dict(self):
        """모델을 딕셔너리로 변환"""
        return {
            "notification_id": self.notification_id,
            "user_id": self.user_id,
            "type": self.type.value if self.type else None,
            "title": self.title,
            "content": self.content,
            "related_id": self.related_id,
            "is_read": self.is_read,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }