"""
API 응답 스키마 (Pydantic)
"""

from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class UserResponse(BaseModel):
    """사용자 정보 응답"""
    user_id: int
    email: str
    name: str
    nickname: str
    language: str
    profile_image: Optional[str]
    social_provider: str


class LoginResponse(BaseModel):
    """로그인 응답 (HttpOnly Cookie 사용)"""
    user: UserResponse
    is_new_user: bool = False
    message: str = "로그인 성공"


class TokenRefreshResponse(BaseModel):
    """토큰 갱신 응답"""
    message: str = "토큰 갱신 성공"


class SearchUserResponse(BaseModel):
    """사용자 검색 응답"""
    user_id: int
    email: str
    name: str
    nickname: str
    profile_image: Optional[str]


class FriendRequestResponse(BaseModel):
    """친구 요청 정보"""
    friend_id: int
    requester_id: int
    requester_name: str
    requester_nickname: str
    requester_email: str
    requester_profile_image: Optional[str]
    status: str
    created_at: datetime


class FriendRequestListResponse(BaseModel):
    """친구 요청 목록 응답"""
    requests: List[FriendRequestResponse]


class FriendResponse(BaseModel):
    """친구 정보"""
    friend_id: int
    user_id: int
    name: str
    nickname: str
    email: str
    profile_image: Optional[str]
    created_at: datetime


class FriendListResponse(BaseModel):
    """친구 목록 응답"""
    friends: List[FriendResponse]


class MessageResponse(BaseModel):
    """일반 메시지 응답"""
    message: str


class SetupEmailResponse(BaseModel):
    """이메일 설정 응답"""
    email: str
    message: str = "이메일 설정 성공"


class VerifyTokenResponse(BaseModel):
    """토큰 검증 응답"""
    valid: bool
    message: str


class NotificationResponse(BaseModel):
    """알림 정보"""
    notification_id: int
    user_id: int
    type: str
    title: str
    content: Optional[str]
    related_id: Optional[int]
    is_read: bool
    created_at: datetime


class NotificationListResponse(BaseModel):
    """알림 목록 응답"""
    notifications: List[NotificationResponse]
    total_count: int
    unread_count: int
