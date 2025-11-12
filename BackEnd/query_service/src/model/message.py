from sqlalchemy import Column, BigInteger, Text, Boolean, DateTime, Enum as SQLEnum, ForeignKey
from sqlalchemy.orm import relationship, backref
from sqlalchemy.sql import func
from .base import Base
import enum


class MessageType(str, enum.Enum):
    TEXT = 'TEXT'
    IMAGE = 'IMAGE'
    NOTICE = 'NOTICE'
    SYSTEM = 'SYSTEM'


class Message(Base):
    """메시지 모델"""
    __tablename__ = "messages"

    message_id = Column(BigInteger, primary_key=True, autoincrement=True)
    project_id = Column(BigInteger, ForeignKey('projects.project_id'), nullable=False)
    sender_id = Column(BigInteger, ForeignKey('users.user_id'), nullable=False)
    content = Column(Text, nullable=True)
    message_type = Column(SQLEnum(MessageType), default=MessageType.TEXT)
    canvas_id = Column(BigInteger, nullable=True)  # 캔버스 ID 추가
    reply_to = Column(BigInteger, nullable=True)
    is_deleted = Column(Boolean, default=False)
    is_updated = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    is_schedule = Column(Boolean, default=False)

    user = relationship("User", backref="messages", lazy="select", uselist=False)
    media = relationship("MediaFile", backref="messages", lazy="select", uselist=False)
    project = relationship("Project", back_populates="messages", lazy="select", uselist=False)


class MessageMention(Base):
    """메시지 멘션 모델"""
    __tablename__ = "message_mentions"

    mention_id = Column(BigInteger, primary_key=True, autoincrement=True)
    message_id = Column(BigInteger, ForeignKey('messages.message_id'), nullable=False)
    mentioned_user_id = Column(BigInteger, ForeignKey('users.user_id'), nullable=False)
    created_at = Column(DateTime, server_default=func.now())