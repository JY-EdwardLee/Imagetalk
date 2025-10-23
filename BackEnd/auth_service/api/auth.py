"""
인증 API 엔드포인트
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from database import get_db
from schema import LoginRequest, LoginResponse, UserResponse
from service import AuthService

router = APIRouter()

@router.post("/login", response_model=LoginResponse)
async def login(login_data: LoginRequest, db: Session = Depends(get_db)):
    """
    Test Login
    
    1. DB에서 사용자 조회 (email)
    2. 존재하면 Access Token 발급 (user_id 포함)
    3. Token + User 객체 반환
    
    * 비밀번호 검증 없이 이메일만으로 로그인 (테스트용)
    """
    # Service Layer에서 로그인 처리
    access_token, user = AuthService.login(login_data.email, db)
    
    # 응답 반환
    return LoginResponse(
        access_token=access_token,
        user=UserResponse(
            user_id=user.user_id,
            email=user.email,
            name=user.name,
            nickname=user.nickname,
            language=user.language,
            profile_image=user.profile_image,
            social_provider=user.social_provider.value
        )
    )