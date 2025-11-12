"""
API 요청 스키마 (Pydantic)
"""

from pydantic import BaseModel, EmailStr, Field
from typing import Optional


class LoginRequest(BaseModel):
    """Test 로그인 요청 (email만)"""
    email: str


class GoogleCallbackRequest(BaseModel):
    """Google OAuth 콜백 요청"""
    code: str


class KakaoCallbackRequest(BaseModel):
    """Kakao OAuth 콜백 요청"""
    code: str


class NaverCallbackRequest(BaseModel):
    """Naver OAuth 콜백 요청"""
    code: str
    state: str


class SearchUserByEmailRequest(BaseModel):
    """이메일로 사용자 검색 요청"""
    email: EmailStr


class AddFriendRequest(BaseModel):
    """친구 추가 요청"""
    receiver_email: EmailStr


class AcceptFriendRequest(BaseModel):
    """친구 요청 수락"""
    friend_id: int


class RejectFriendRequest(BaseModel):
    """친구 요청 거절"""
    friend_id: int


class CancelFriendRequest(BaseModel):
    """친구 요청 취소"""
    friend_id: int


class RefreshTokenRequest(BaseModel):
    """토큰 갱신 요청"""
    pass  # Refresh Token은 HttpOnly Cookie에서 자동 추출


class SetupEmailRequest(BaseModel):
    """이메일 설정 요청"""
    email: EmailStr


class UpdateUserRequest(BaseModel):
    """사용자 정보 수정 요청"""
    email: Optional[EmailStr] = Field(None, description="이메일 주소")
    nickname: Optional[str] = Field(None, min_length=1, max_length=50, description="닉네임 (1~50자)")
    language: Optional[str] = Field(None, max_length=50, description="언어 설정 (예: ko, en, ja)")
    profile_image: Optional[str] = Field(None, max_length=255, description="프로필 이미지 URL (클라이언트에서 업로드 후 변환된 URL)")


class VerifyTokenRequest(BaseModel):
    """토큰 검증 요청"""
    token: str = Field(..., description="검증할 JWT Access Token")
