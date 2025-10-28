"""
인증 API 엔드포인트
"""

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session
from database import get_db
from schema import LoginRequest, GoogleCallbackRequest, LoginResponse, UserResponse
from service import AuthService
from service.google_oauth_service import GoogleOAuthService
from service.user_service import UserService
from security import create_access_token
# 두 가지 실행 환경을 모두 지원하는 조건부 import
try:
    # auth_service 폴더에서 직접 실행할 때
    from config import settings
except ImportError:
    # BackEnd 폴더에서 alembic 등으로 실행할 때
    from auth_service.config import settings

router = APIRouter()


@router.get("/health")
async def health_check():
    """
    Auth Service 헬스 체크
    """
    return {"status": "healthy", "service": "auth"}

# Test login
@router.post("/login", response_model=LoginResponse)
async def login(
    login_data: LoginRequest,
    response: Response,
    db: Session = Depends(get_db)
):
    """
    Test Login (HttpOnly Cookie)
    
    1. DB에서 사용자 조회 (email)
    2. 존재하면 Access Token 발급 (user_id 포함)
    3. HttpOnly Cookie에 JWT 저장
    4. User 객체만 반환
    
    * 비밀번호 검증 없이 이메일만으로 로그인 (테스트용)
    """
    # Service Layer에서 로그인 처리
    access_token, user = AuthService.login(login_data.email, db)
    
    # HttpOnly Cookie에 JWT 저장
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,           # JavaScript 접근 차단 (XSS 방어)
        secure=not settings.DEBUG,  # HTTPS에서만 전송 (production)
        samesite="lax",          # CSRF 방어
        max_age=86400,           # 24시간 (초 단위)
        path="/"                 # 모든 경로에서 사용
    )
    
    # 응답 (사용자 정보만)
    return LoginResponse(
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

# code -> 백은드로 받아와서, access token 발급 -> 사용자 정보 추출.
@router.post("/google/token", response_model=LoginResponse)
async def google_token(
    callback_data: GoogleCallbackRequest,
    response: Response,
    db: Session = Depends(get_db)
):
    """
    Google OAuth 토큰 처리 (HttpOnly Cookie)
    
    Flow:
    1. Authorization code를 Google Access Token으로 교환
    2. Access Token으로 Google에서 사용자 정보 조회
    3. DB에서 사용자 조회 또는 생성
    4. JWT Access Token 발급
    5. HttpOnly Cookie에 JWT 저장
    6. 사용자 정보만 반환
    """
    # 1. Google OAuth 처리 (code → user info)
    google_user_info = GoogleOAuthService.process_oauth_callback(callback_data.code)
    
    # 2. 사용자 조회 또는 생성
    user = UserService.get_or_create_google_user(db, google_user_info)
    
    # 3. JWT Access Token 발급
    access_token = create_access_token(
        data={"user_id": user.user_id},
        expires_hours=24
    )
    
    # 4. HttpOnly Cookie에 JWT 저장
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,           # JavaScript 접근 차단 (XSS 방어)
        secure=not settings.DEBUG,  # HTTPS에서만 전송 (production)
        samesite="lax",          # CSRF 방어
        max_age=86400,           # 24시간 (초 단위)
        path="/"                 # 모든 경로에서 사용
    )
    
    # 5. 응답 (사용자 정보만)
    return LoginResponse(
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


@router.post("/logout")
async def logout(response: Response):
    """
    로그아웃
    
    HttpOnly Cookie 삭제
    """
    response.delete_cookie(
        key="access_token",
        path="/"
    )
    
    return {"message": "로그아웃 성공"}
