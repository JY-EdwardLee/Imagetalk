"""
채팅 메시지 스키마 정의
=====================

이 파일은 채팅 서비스에서 사용하는 모든 메시지 스키마를 정의합니다.

주요 스키마:
1. ChatMessage: 일반 채팅 메시지
2. UserEvent: 사용자 이벤트 (입장/퇴장)
3. SystemEvent: 시스템 이벤트 (알림, 공지)
4. WebSocketMessage: 웹소켓 메시지
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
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

class ChatMessage(BaseModel):
    """
    일반 채팅 메시지 스키마 (실제 DB 스키마에 맞춤)
    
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
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat(), description="메시지 생성 시간")

class UserEvent(BaseModel):
    """
    사용자 이벤트 스키마 (입장/퇴장) - 실제 DB 스키마에 맞춤
    
    Attributes:
        type: 이벤트 타입 (user_joined, user_left)
        user_id: 사용자 ID
        project_id: 프로젝트 ID
        message: 이벤트 메시지
        timestamp: 이벤트 발생 시간
    """
    type: MessageType = Field(..., description="이벤트 타입")
    user_id: int = Field(..., description="사용자 ID")
    project_id: int = Field(..., description="프로젝트 ID")
    message: str = Field(..., description="이벤트 메시지")
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat(), description="이벤트 발생 시간")

class SystemEvent(BaseModel):
    """
    시스템 이벤트 스키마 (알림, 공지사항)
    
    Attributes:
        type: 이벤트 타입 (system)
        event_type: 시스템 이벤트 타입
        room_id: 채팅방 ID (선택사항)
        message: 시스템 메시지
        data: 추가 데이터
        timestamp: 이벤트 발생 시간
    """
    type: MessageType = MessageType.SYSTEM
    event_type: str = Field(..., description="시스템 이벤트 타입")
    room_id: Optional[str] = Field(None, description="채팅방 ID")
    message: str = Field(..., description="시스템 메시지")
    data: Optional[Dict[str, Any]] = Field(None, description="추가 데이터")
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat(), description="이벤트 발생 시간")

class WebSocketMessage(BaseModel):
    """
    웹소켓 메시지 스키마
    
    Attributes:
        type: 메시지 타입
        content: 메시지 내용 (선택사항)
        user_id: 사용자 ID (선택사항)
        room_id: 채팅방 ID (선택사항)
        timestamp: 메시지 생성 시간
    """
    type: MessageType = Field(..., description="메시지 타입")
    content: Optional[str] = Field(None, description="메시지 내용")
    user_id: Optional[str] = Field(None, description="사용자 ID")
    room_id: Optional[str] = Field(None, description="채팅방 ID")
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat(), description="메시지 생성 시간")

class RoomInfo(BaseModel):
    """
    채팅방 정보 스키마
    
    Attributes:
        room_id: 채팅방 ID
        name: 채팅방 이름
        user_count: 사용자 수
        users: 사용자 목록
        created_at: 생성 시간
    """
    room_id: str = Field(..., description="채팅방 ID")
    name: str = Field(..., description="채팅방 이름")
    user_count: int = Field(..., description="사용자 수")
    users: List[str] = Field(..., description="사용자 목록")
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat(), description="생성 시간")

class ConnectionInfo(BaseModel):
    """
    연결 정보 스키마
    
    Attributes:
        connection_id: 연결 ID
        user_id: 사용자 ID
        room_id: 채팅방 ID
        connected_at: 연결 시간
        status: 연결 상태
    """
    connection_id: str = Field(..., description="연결 ID")
    user_id: str = Field(..., description="사용자 ID")
    room_id: str = Field(..., description="채팅방 ID")
    connected_at: str = Field(..., description="연결 시간")
    status: str = Field(default="connected", description="연결 상태")

# Kafka 메시지 스키마
class KafkaChatMessage(BaseModel):
    """
    Kafka로 전송할 채팅 메시지 스키마
    
    Attributes:
        message_type: 메시지 타입
        user_id: 사용자 ID
        room_id: 채팅방 ID
        content: 메시지 내용
        timestamp: 메시지 생성 시간
        metadata: 추가 메타데이터
    """
    message_type: str = Field(..., description="메시지 타입")
    user_id: str = Field(..., description="사용자 ID")
    room_id: str = Field(..., description="채팅방 ID")
    content: str = Field(..., description="메시지 내용")
    timestamp: str = Field(..., description="메시지 생성 시간")
    metadata: Optional[Dict[str, Any]] = Field(None, description="추가 메타데이터")

class KafkaUserEvent(BaseModel):
    """
    Kafka로 전송할 사용자 이벤트 스키마 (실제 DB 스키마에 맞춤)
    
    Attributes:
        event_type: 이벤트 타입
        user_id: 사용자 ID
        project_id: 프로젝트 ID
        message: 이벤트 메시지
        timestamp: 이벤트 발생 시간
    """
    event_type: str = Field(..., description="이벤트 타입")
    user_id: int = Field(..., description="사용자 ID")
    project_id: int = Field(..., description="프로젝트 ID")
    message: str = Field(..., description="이벤트 메시지")
    timestamp: str = Field(..., description="이벤트 발생 시간")

# 새로운 스키마들 추가
class ProjectInfo(BaseModel):
    """
    프로젝트 정보 스키마
    
    Attributes:
        project_id: 프로젝트 ID
        name: 프로젝트 이름
        description: 프로젝트 설명
        is_private: 비공개 여부
        max_members: 최대 멤버 수
        owner_id: 소유자 ID
        invite_url: 초대 URL
        created_at: 생성 시간
    """
    project_id: int = Field(..., description="프로젝트 ID")
    name: str = Field(..., description="프로젝트 이름")
    description: Optional[str] = Field(None, description="프로젝트 설명")
    is_private: bool = Field(default=False, description="비공개 여부")
    max_members: int = Field(default=10, description="최대 멤버 수")
    owner_id: int = Field(..., description="소유자 ID")
    invite_url: Optional[str] = Field(None, description="초대 URL")
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat(), description="생성 시간")

class ProjectMember(BaseModel):
    """
    프로젝트 멤버 스키마
    
    Attributes:
        project_member_id: 프로젝트 멤버 ID
        project_id: 프로젝트 ID
        user_id: 사용자 ID
        role: 역할 (OWNER, MEMBER)
        joined_at: 가입 시간
    """
    project_member_id: int = Field(..., description="프로젝트 멤버 ID")
    project_id: int = Field(..., description="프로젝트 ID")
    user_id: int = Field(..., description="사용자 ID")
    role: str = Field(default="MEMBER", description="역할 (OWNER, MEMBER)")
    joined_at: str = Field(default_factory=lambda: datetime.now().isoformat(), description="가입 시간")

class MessageMention(BaseModel):
    """
    메시지 멘션 스키마
    
    Attributes:
        mention_id: 멘션 ID
        message_id: 메시지 ID
        mentioned_user_id: 멘션된 사용자 ID
        created_at: 생성 시간
    """
    mention_id: int = Field(..., description="멘션 ID")
    message_id: int = Field(..., description="메시지 ID")
    mentioned_user_id: int = Field(..., description="멘션된 사용자 ID")
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat(), description="생성 시간")

class UserInfo(BaseModel):
    """
    사용자 정보 스키마
    
    Attributes:
        user_id: 사용자 ID
        email: 이메일
        name: 이름
        nickname: 닉네임
        language: 언어
        profile_image: 프로필 이미지
        social_provider: 소셜 제공자
        is_deleted: 삭제 여부
        created_at: 생성 시간
        updated_at: 수정 시간
    """
    user_id: int = Field(..., description="사용자 ID")
    email: str = Field(..., description="이메일")
    name: str = Field(..., description="이름")
    nickname: str = Field(..., description="닉네임")
    language: str = Field(..., description="언어")
    profile_image: Optional[str] = Field(None, description="프로필 이미지")
    social_provider: str = Field(..., description="소셜 제공자 (google, kakao, naver)")
    is_deleted: bool = Field(default=False, description="삭제 여부")
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat(), description="생성 시간")
    updated_at: str = Field(default_factory=lambda: datetime.now().isoformat(), description="수정 시간")
