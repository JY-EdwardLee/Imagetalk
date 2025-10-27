"""
사용자 관련 스키마 정의
======================

사용자 이벤트와 관련된 모든 스키마를 정의합니다.
"""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from .chat_schemas import MessageType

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

class User(BaseModel):
    """
    사용자 정보 스키마 (users 테이블과 매핑)
    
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
