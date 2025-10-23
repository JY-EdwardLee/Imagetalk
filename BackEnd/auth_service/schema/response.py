"""
API 응답 스키마 (Pydantic)
"""

from pydantic import BaseModel
from typing import Optional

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
    """로그인 응답"""
    access_token: str
    token_type: str = "Bearer"
    user: UserResponse

