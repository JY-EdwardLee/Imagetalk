"""
메시지 관련 Pydantic 스키마
"""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class MessageUpdateRequest(BaseModel):
    """메시지 수정 요청 스키마"""
    content: str = Field(..., min_length=1, max_length=1000, description="수정할 메시지 내용")


class MessageResponse(BaseModel):
    """메시지 응답 스키마"""
    message_id: int
    sender_id: int
    content: str
    message_type: str
    is_updated: bool
    is_schedule: bool = Field(default=False, description="AI 모델로 판단한 일정 메시지 여부")
    created_at: str
    updated_at: Optional[str] = None


class UnreadCountResponse(BaseModel):
    """읽지 않은 메시지 수 응답 스키마"""
    project_id: int
    unread_count: int
    last_read_message_id: Optional[int] = None


class ReadReceiptRequest(BaseModel):
    """읽음 처리 요청 스키마"""
    last_read_message_id: int = Field(..., description="마지막으로 읽은 메시지 ID")

