"""
Google OAuth 서비스
Google API와 통신하여 토큰 교환 및 사용자 정보 조회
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


class GoogleOAuthService:
    """Google OAuth 처리 서비스"""
    
    # Google OAuth 엔드포인트
    TOKEN_URL = "https://oauth2.googleapis.com/token"
    USERINFO_URL = "https://www.googleapis.com/oauth2/v2/userinfo"
    
    @staticmethod
    def exchange_code_for_token(code: str) -> str:
        """
        Authorization code를 Access Token으로 교환
        
        Args:
            code: Google에서 받은 authorization code
            
        Returns:
            str: Access Token
            
        Raises:
            HTTPException: 토큰 교환 실패 시
        """
        data = {
            "code": code,
            "client_id": settings.GOOGLE_CLIENT_ID,
            "client_secret": settings.GOOGLE_CLIENT_SECRET,
            "redirect_uri": settings.GOOGLE_REDIRECT_URI,
            "grant_type": "authorization_code"
        }
        
        try:
            response = requests.post(
                GoogleOAuthService.TOKEN_URL,
                data=data,
                timeout=10
            )
            response.raise_for_status()
            
            token_data = response.json()
            access_token = token_data.get("access_token")
            
            if not access_token:
                raise HTTPException(
                    status_code=400,
                    detail="Google에서 access_token을 받지 못했습니다."
                )
            
            return access_token
            
        except requests.RequestException as e:
            raise HTTPException(
                status_code=500,
                detail=f"Google 토큰 요청 실패: {str(e)}"
            )
    
    @staticmethod
    def get_user_info(access_token: str) -> Dict:
        """
        Access Token으로 Google 사용자 정보 조회
        
        Args:
            access_token: Google Access Token
            
        Returns:
            Dict: 사용자 정보 (email, name, picture 등)
            
        Raises:
            HTTPException: 사용자 정보 조회 실패 시
        """
        headers = {
            "Authorization": f"Bearer {access_token}"
        }
        
        try:
            response = requests.get(
                GoogleOAuthService.USERINFO_URL,
                headers=headers,
                timeout=10
            )
            response.raise_for_status()
            
            user_info = response.json()
            
            # 필수 필드 확인
            if not user_info.get("id"):
                raise HTTPException(
                    status_code=400,
                    detail="Google에서 사용자 ID를 받지 못했습니다."
                )
            
            if not user_info.get("email"):
                raise HTTPException(
                    status_code=400,
                    detail="Google에서 이메일 정보를 받지 못했습니다."
                )
            
            # 표준화된 사용자 정보 반환 (google_id 추가)
            return {
                "google_id": user_info.get("id"),  # Google 고유 ID
                "email": user_info.get("email"),
                "name": user_info.get("name"),
                "picture": user_info.get("picture")
            }
            
        except requests.RequestException as e:
            raise HTTPException(
                status_code=500,
                detail=f"Google 사용자 정보 요청 실패: {str(e)}"
            )
    
    @staticmethod
    def process_oauth_callback(code: str) -> Dict:
        """
        OAuth 콜백 전체 프로세스 처리
        
        Args:
            code: Authorization code
            
        Returns:
            Dict: Google 사용자 정보
        """
        # 1. Code → Access Token
        access_token = GoogleOAuthService.exchange_code_for_token(code)
        
        # 2. Access Token → User Info
        user_info = GoogleOAuthService.get_user_info(access_token)
        
        return user_info

