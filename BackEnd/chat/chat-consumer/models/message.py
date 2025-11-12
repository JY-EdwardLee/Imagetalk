"""
메시지 관련 SQLAlchemy 모델
"""

from sqlalchemy import Column, BigInteger, Text, Boolean, DateTime, Enum as SQLEnum
from sqlalchemy.sql import func
from db.database import Base
import enum


class MessageType(str, enum.Enum):
    TEXT = 'TEXT'
    IMAGE = 'IMAGE'
    NOTICE = 'NOTICE'
    SYSTEM = 'SYSTEM'


class Message(Base):
    """메시지 모델"""
    __tablename__ = "messages"
    
    message_id = Column(BigInteger, primary_key=True, autoincrement=False)  # Redis에서 생성한 ID 사용
    project_id = Column(BigInteger, nullable=False)
    sender_id = Column(BigInteger, nullable=False)
    content = Column(Text, nullable=True)
    message_type = Column(SQLEnum(MessageType), default=MessageType.TEXT)
    canvas_id = Column(BigInteger, nullable=True)  # 캔버스 ID 추가
    reply_to = Column(BigInteger, nullable=True)
    is_deleted = Column(Boolean, default=False)
    is_updated = Column(Boolean, default=False)
    is_schedule = Column(Boolean, default=False)  # AI 모델로 판단한 일정 메시지 여부
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class MessageMention(Base):
    """메시지 멘션 모델"""
    __tablename__ = "message_mentions"
    
    mention_id = Column(BigInteger, primary_key=True, autoincrement=True)
    message_id = Column(BigInteger, nullable=False)
    mentioned_user_id = Column(BigInteger, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
