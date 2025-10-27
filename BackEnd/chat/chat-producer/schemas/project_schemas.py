"""
프로젝트 관련 스키마 정의
========================

프로젝트와 관련된 모든 스키마를 정의합니다.
"""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class Project(BaseModel):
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
    프로젝트 멤버 스키마 (project_members 테이블과 매핑)
    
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
    메시지 멘션 스키마 (message_mentions 테이블과 매핑)
    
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
