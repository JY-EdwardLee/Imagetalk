"""
알림 관련 SQLAlchemy 모델
"""

from sqlalchemy import Column, BigInteger, String, Text, Boolean, DateTime, Enum as SQLEnum, Index
from sqlalchemy.sql import func
from db.database import Base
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
    user_id = Column(BigInteger, nullable=False, index=True)
    type = Column(SQLEnum(NotificationType), nullable=False)
    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=True)
    related_id = Column(BigInteger, nullable=True)  # friend_id 또는 schedule_id
    is_read = Column(Boolean, default=False, nullable=False, index=True)
    created_at = Column(DateTime, server_default=func.now(), nullable=False, index=True)
    
    # 인덱스 설정
    __table_args__ = (
        Index('idx_user_read', 'user_id', 'is_read'),
        Index('idx_user_created', 'user_id', 'created_at'),
    )

