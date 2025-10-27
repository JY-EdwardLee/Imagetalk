"""
채팅 관??SQLAlchemy 모델
========================

채팅�?�?채팅 메시지�??�한 ?�이?�베?�스 모델???�의?�니??
"""

from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from db.database import Base


class ChatRoom(Base):
    """
    채팅�?모델
    
    Attributes:
        id: 채팅�?고유 ID
        project_id: ?�로?�트 ID
        name: 채팅�??�름
        description: 채팅�??�명
        created_at: ?�성 ?�간
        updated_at: ?�정 ?�간
    """
    __tablename__ = "chat_rooms"
    
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # 관�??�정
    messages = relationship("ChatMessage", back_populates="room", cascade="all, delete-orphan")


class ChatMessage(Base):
    """
    채팅 메시지 모델
    
    Attributes:
        id: 메시지 고유 ID
        room_id: 채팅�?ID
        user_id: ?�용??ID
        message: 메시지 ?�용
        created_at: ?�성 ?�간
    """
    __tablename__ = "chat_messages"
    
    id = Column(Integer, primary_key=True, index=True)
    room_id = Column(Integer, ForeignKey("chat_rooms.id"), nullable=False, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    message = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # 관�??�정
    room = relationship("ChatRoom", back_populates="messages")

