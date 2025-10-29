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


class RefreshTokenRequest(BaseModel):
    """토큰 갱신 요청"""
    pass  # Refresh Token은 HttpOnly Cookie에서 자동 추출


class SetupEmailRequest(BaseModel):
    """이메일 설정 요청"""
    email: EmailStr
