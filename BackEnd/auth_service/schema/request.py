"""
API 요청 스키마 (Pydantic)
"""

from pydantic import BaseModel, EmailStr


class LoginRequest(BaseModel):
    """Test 로그인 요청 (email만)"""
    email: str


class GoogleCallbackRequest(BaseModel):
    """Google OAuth 콜백 요청"""
    code: str


class SearchUserByEmailRequest(BaseModel):
    """이메일로 사용자 검색 요청"""
    email: EmailStr


class AddFriendRequest(BaseModel):
    """친구 추가 요청"""
    receiver_email: EmailStr


class AcceptFriendRequest(BaseModel):
    """친구 요청 수락"""
    friend_id: int
