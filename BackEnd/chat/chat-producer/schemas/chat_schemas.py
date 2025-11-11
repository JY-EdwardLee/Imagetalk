"""
채팅 관련 스키마 정의
====================

채팅 메시지와 관련된 모든 스키마를 정의합니다.
"""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from enum import Enum

class MessageType(str, Enum):
    """메시지 타입 열거형"""
    MESSAGE = "message"           # 일반 채팅 메시지
    USER_JOINED = "user_joined"   # 사용자 입장
    USER_LEFT = "user_left"       # 사용자 퇴장
    SYSTEM = "system"             # 시스템 메시지
    PING = "ping"                 # 연결 상태 확인
    PONG = "pong"                 # 연결 상태 응답
    TYPING = "typing"             # 입력 중 표시
    MESSAGE_UPDATE = "message_update"  # 메시지 수정
    MESSAGE_DELETE = "message_delete"  # 메시지 삭제

class Message(BaseModel):
    """
    채팅 메시지 스키마 (messages 테이블과 매핑)
    
    Attributes:
        type: 메시지 타입 (message)
        sender_id: 발신자 ID (user_id)
        project_id: 프로젝트 ID (room_id)
        content: 메시지 내용
        message_type: 메시지 타입 (TEXT, IMAGE, NOTICE)
        reply_to: 답장 대상 메시지 ID
        timestamp: 메시지 생성 시간
    """
    type: MessageType = MessageType.MESSAGE
    sender_id: int = Field(..., description="발신자 ID (user_id)")
    project_id: int = Field(..., description="프로젝트 ID (project_id)")
    content: str = Field(..., min_length=1, max_length=1000, description="메시지 내용")
    message_type: str = Field(default="TEXT", description="메시지 타입 (TEXT, IMAGE, NOTICE)")
    reply_to: Optional[int] = Field(None, description="답장 대상 메시지 ID")
    isSchedule: Optional[bool] = Field(False, description="AI 모델로 판단한 일정 메시지 여부")
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat(), description="메시지 생성 시간")

class SocketIOMessage(BaseModel):
    """
    Socket.IO 메시지 스키마
    
    Attributes:
        type: 메시지 타입
        user_id: 사용자 ID
        room_id: 채팅방 ID
        content: 메시지 내용
        timestamp: 메시지 생성 시간
        metadata: 추가 메타데이터
    """
    type: MessageType = Field(..., description="메시지 타입")
    user_id: str = Field(..., description="사용자 ID")
    room_id: str = Field(..., description="채팅방 ID")
    content: str = Field(..., description="메시지 내용")
    timestamp: str = Field(..., description="메시지 생성 시간")
    metadata: Optional[dict] = Field(None, description="추가 메타데이터")

class RoomInfo(BaseModel):
    """
    채팅방 정보 스키마
    
    Attributes:
        room_id: 채팅방 ID
        name: 채팅방 이름
        user_count: 사용자 수
        max_users: 최대 사용자 수
        created_at: 생성 시간
    """
    room_id: str = Field(..., description="채팅방 ID")
    name: str = Field(..., description="채팅방 이름")
    user_count: int = Field(..., description="사용자 수")
    max_users: int = Field(default=10, description="최대 사용자 수")
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat(), description="생성 시간")

class ConnectionInfo(BaseModel):
    """
    연결 정보 스키마
    
    Attributes:
        connection_id: 연결 ID
        user_id: 사용자 ID
        room_id: 채팅방 ID
        connected_at: 연결 시간
        last_activity: 마지막 활동 시간
    """
    connection_id: str = Field(..., description="연결 ID")
    user_id: str = Field(..., description="사용자 ID")
    room_id: str = Field(..., description="채팅방 ID")
    connected_at: str = Field(default_factory=lambda: datetime.now().isoformat(), description="연결 시간")
    last_activity: str = Field(default_factory=lambda: datetime.now().isoformat(), description="마지막 활동 시간")

class CreateGroupChatRequest(BaseModel):
    """
    그룹 채팅방 생성 요청 스키마
    
    Attributes:
        name: 채팅방 이름
        description: 채팅방 설명
        participant_emails: 참여할 사용자들의 이메일 리스트
    """
    name: str = Field(..., min_length=1, max_length=100, description="채팅방 이름")
    description: Optional[str] = Field(None, max_length=500, description="채팅방 설명")
    participant_emails: list[str] = Field(..., min_items=1, description="참여할 사용자들의 이메일 리스트")

class InviteMemberRequest(BaseModel):
    """
    그룹 채팅방 멤버 초대 요청 스키마
    
    Attributes:
        user_email: 초대할 사용자의 이메일
    """
    user_email: str = Field(..., description="초대할 사용자의 이메일")

class TransferOwnershipRequest(BaseModel):
    """
    방장 권한 위임 요청 스키마
    
    Attributes:
        new_owner_id: 새로운 방장이 될 사용자 ID
    """
    new_owner_id: int = Field(..., description="새로운 방장이 될 사용자 ID")