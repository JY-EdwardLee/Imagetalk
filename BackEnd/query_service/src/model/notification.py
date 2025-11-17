from sqlalchemy import Column, BigInteger, String, DateTime, Boolean, Enum, ForeignKey, UniqueConstraint, Text, Index, Integer
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .base import Base
import enum

class NotificationType(str, enum.Enum):
    """알림 타입"""
    FRIEND_REQUEST = "FRIEND_REQUEST"
    FRIEND_REQUEST_ACCEPTED = "FRIEND_REQUEST_ACCEPTED"
    SCHEDULE_ENDING = "SCHEDULE_ENDING"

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

    user = relationship("User", back_populates="notifications")

    # 인덱스 설정
    __table_args__ = (
        Index('idx_user_read', 'user_id', 'is_read'),
        Index('idx_user_created', 'user_id', 'created_at'),
    )

    def __repr__(self):
        return f"<Notification(notification_id={self.notification_id}, user_id={self.user_id}, type={self.type}, is_read={self.is_read})>"