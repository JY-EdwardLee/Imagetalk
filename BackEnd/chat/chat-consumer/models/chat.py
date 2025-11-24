"""
채팅 관련 SQLAlchemy 모델
========================

채팅방과 채팅 메시지에 대한 데이터베이스 모델을 정의합니다.
"""

from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from db.database import Base


class ChatRoom(Base):
    """
    채팅방 모델
    
    Attributes:
        id: 채팅방 고유 ID
        project_id: 프로젝트 ID
        name: 채팅방 이름
        description: 채팅방 설명
        created_at: 생성 시간
        updated_at: 수정 시간
    """
    __tablename__ = "chat_rooms"
    
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # 관계 설정
    messages = relationship("ChatMessage", back_populates="room", cascade="all, delete-orphan")


class ChatMessage(Base):
    """
    채팅 메시지 모델
    
    Attributes:
        id: 메시지 고유 ID
        room_id: 채팅방 ID
        user_id: 사용자 ID
        message: 메시지 내용
        created_at: 생성 시간
    """
    __tablename__ = "chat_messages"
    
    id = Column(Integer, primary_key=True, index=True)
    room_id = Column(Integer, ForeignKey("chat_rooms.id"), nullable=False, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    message = Column(Text, nullable=False)
    is_schedule = Column(Boolean, default=False)  # AI 모델로 판단한 일정 메시지 여부
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # 관계 설정
    room = relationship("ChatRoom", back_populates="messages")
