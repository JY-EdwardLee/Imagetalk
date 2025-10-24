"""
API 요청 스키마 (Pydantic)
"""

from pydantic import BaseModel


class LoginRequest(BaseModel):
    """Test 로그인 요청 (email만)"""
    email: str


class GoogleCallbackRequest(BaseModel):
    """Google OAuth 콜백 요청"""
    code: str
