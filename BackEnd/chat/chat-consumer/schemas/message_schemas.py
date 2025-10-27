"""
메시지 관련 스키마 정의
======================

메시지 처리와 관련된 모든 스키마를 정의합니다.
"""

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime

class ProcessedMessage(BaseModel):
    """
    처리된 메시지 스키마
    
    Attributes:
        message_id: 메시지 ID
        project_id: 프로젝트(채팅방) ID
        sender_id: 발신자 ID
        content: 메시지 내용
        message_type: 메시지 타입
        processed_at: 처리 시간
        status: 처리 상태
    """
    message_id: Optional[int] = Field(None, description="메시지 ID")
    project_id: int = Field(..., description="프로젝트(채팅방) ID")
    sender_id: int = Field(..., description="발신자 ID")
    content: str = Field(..., description="메시지 내용")
    message_type: str = Field(default="TEXT", description="메시지 타입")
    processed_at: str = Field(default_factory=lambda: datetime.now().isoformat(), description="처리 시간")
    status: str = Field(default="processed", description="처리 상태")

class UserActivity(BaseModel):
    """
    사용자 활동 스키마
    
    Attributes:
        user_id: 사용자 ID
        project_id: 프로젝트(채팅방) ID
        activity_type: 활동 타입 (joined, left, message_sent)
        timestamp: 활동 시간
        metadata: 추가 메타데이터
    """
    user_id: int = Field(..., description="사용자 ID")
    project_id: int = Field(..., description="프로젝트(채팅방) ID")
    activity_type: str = Field(..., description="활동 타입")
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat(), description="활동 시간")
    metadata: Optional[Dict[str, Any]] = Field(None, description="추가 메타데이터")

class SystemNotification(BaseModel):
    """
    시스템 알림 스키마
    
    Attributes:
        notification_id: 알림 ID
        project_id: 프로젝트(채팅방) ID
        notification_type: 알림 타입
        message: 알림 메시지
        target_users: 대상 사용자들
        created_at: 생성 시간
    """
    notification_id: Optional[int] = Field(None, description="알림 ID")
    project_id: int = Field(..., description="프로젝트(채팅방) ID")
    notification_type: str = Field(..., description="알림 타입")
    message: str = Field(..., description="알림 메시지")
    target_users: Optional[list] = Field(None, description="대상 사용자들")
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat(), description="생성 시간")
