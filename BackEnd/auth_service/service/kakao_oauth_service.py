"""
Kakao OAuth 서비스
Kakao API와 통신하여 토큰 교환 및 사용자 정보 조회
"""

import requests
from typing import Dict, Optional
from fastapi import HTTPException
# 두 가지 실행 환경을 모두 지원하는 조건부 import
try:
    # auth_service 폴더에서 직접 실행할 때
    from config import settings
except ImportError:
    # BackEnd 폴더에서 alembic 등으로 실행할 때
    from auth_service.config import settings


class KakaoOAuthService:
    """Kakao OAuth 처리 서비스"""
    
    # Kakao OAuth 엔드포인트
    TOKEN_URL = "https://kauth.kakao.com/oauth/token"
    USERINFO_URL = "https://kapi.kakao.com/v2/user/me"
    
    @staticmethod
    def exchange_code_for_token(code: str) -> str:
        """
        Authorization code를 Access Token으로 교환
        
        Args:
            code: Kakao에서 받은 authorization code
            
        Returns:
            str: Access Token
            
        Raises:
            HTTPException: 토큰 교환 실패 시
        """
        data = {
            "grant_type": "authorization_code",
            "client_id": settings.KAKAO_CLIENT_ID,
            "client_secret": settings.KAKAO_CLIENT_SECRET,
            "redirect_uri": settings.KAKAO_REDIRECT_URI,
            "code": code
        }
        
        try:
            response = requests.post(
                KakaoOAuthService.TOKEN_URL,
                data=data,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                timeout=10
            )
            response.raise_for_status()
            
            token_data = response.json()
            access_token = token_data.get("access_token")
            
            if not access_token:
                raise HTTPException(
                    status_code=400,
                    detail="Kakao에서 access_token을 받지 못했습니다."
                )
            
            return access_token
            
        except requests.RequestException as e:
            raise HTTPException(
                status_code=500,
                detail=f"Kakao 토큰 요청 실패: {str(e)}"
            )
    
    @staticmethod
    def get_user_info(access_token: str) -> Dict:
        """
        Access Token으로 Kakao 사용자 정보 조회
        
        Args:
            access_token: Kakao Access Token
            
        Returns:
            Dict: 사용자 정보 (email, nickname, profile_image 등)
            
        Raises:
            HTTPException: 사용자 정보 조회 실패 시
        """
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/x-www-form-urlencoded;charset=utf-8"
        }
        
        try:
            response = requests.get(
                KakaoOAuthService.USERINFO_URL,
                headers=headers,
                timeout=10
            )
            response.raise_for_status()
            
            user_data = response.json()
            
            # Kakao 응답 구조 파싱
            kakao_account = user_data.get("kakao_account", {})
            profile = kakao_account.get("profile", {})
            
            # 이메일 확인 (선택 동의 항목이므로 없을 수 있음)
            email = kakao_account.get("email")
            if not email:
                # 이메일이 없으면 카카오 ID로 임시 이메일 생성
                kakao_id = user_data.get("id")
                email = f"kakao_{kakao_id}@kakao.user"
            
            # 표준화된 사용자 정보 반환
            user_info = {
                "email": email,
                "name": profile.get("nickname", email.split("@")[0]),
                "picture": profile.get("profile_image_url"),
                "kakao_id": user_data.get("id")
            }
            
            return user_info
            
        except requests.RequestException as e:
            raise HTTPException(
                status_code=500,
                detail=f"Kakao 사용자 정보 요청 실패: {str(e)}"
            )
    
    @staticmethod
    def process_oauth_callback(code: str) -> Dict:
        """
        OAuth 콜백 전체 프로세스 처리
        
        Args:
            code: Authorization code
            
        Returns:
            Dict: Kakao 사용자 정보
        """
        # 1. Code → Access Token
        access_token = KakaoOAuthService.exchange_code_for_token(code)
        
        # 2. Access Token → User Info
        user_info = KakaoOAuthService.get_user_info(access_token)
        
        return user_info
