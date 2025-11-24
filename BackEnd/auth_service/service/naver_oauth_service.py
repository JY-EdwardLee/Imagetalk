"""
Naver OAuth 서비스
Naver API와 통신하여 토큰 교환 및 사용자 정보 조회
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


class NaverOAuthService:
    """Naver OAuth 처리 서비스"""
    
    # Naver OAuth 엔드포인트
    TOKEN_URL = "https://nid.naver.com/oauth2.0/token"
    USERINFO_URL = "https://openapi.naver.com/v1/nid/me"
    
    @staticmethod
    def exchange_code_for_token(code: str, state: str) -> str:
        """
        Authorization code를 Access Token으로 교환
        
        Args:
            code: Naver에서 받은 authorization code
            state: CSRF 방지를 위한 state 값
            
        Returns:
            str: Access Token
            
        Raises:
            HTTPException: 토큰 교환 실패 시
        """
        params = {
            "grant_type": "authorization_code",
            "client_id": settings.NAVER_CLIENT_ID,
            "client_secret": settings.NAVER_CLIENT_SECRET,
            "code": code,
            "state": state
        }
        
        try:
            response = requests.post(
                NaverOAuthService.TOKEN_URL,
                params=params,
                timeout=10
            )
            response.raise_for_status()
            
            token_data = response.json()
            access_token = token_data.get("access_token")
            
            if not access_token:
                raise HTTPException(
                    status_code=400,
                    detail="Naver에서 access_token을 받지 못했습니다."
                )
            
            return access_token
            
        except requests.RequestException as e:
            raise HTTPException(
                status_code=500,
                detail=f"Naver 토큰 요청 실패: {str(e)}"
            )
    
    @staticmethod
    def get_user_info(access_token: str) -> Dict:
        """
        Access Token으로 Naver 사용자 정보 조회
        
        Args:
            access_token: Naver Access Token
            
        Returns:
            Dict: 사용자 정보 (email, name, profile_image 등)
            
        Raises:
            HTTPException: 사용자 정보 조회 실패 시
        """
        headers = {
            "Authorization": f"Bearer {access_token}"
        }
        
        try:
            response = requests.get(
                NaverOAuthService.USERINFO_URL,
                headers=headers,
                timeout=10
            )
            response.raise_for_status()
            
            data = response.json()
            
            # Naver 응답 구조 파싱
            if data.get("resultcode") != "00":
                raise HTTPException(
                    status_code=400,
                    detail=f"Naver API 오류: {data.get('message')}"
                )
            
            naver_response = data.get("response", {})
            
            # 이메일 확인
            email = naver_response.get("email")
            if not email:
                # 이메일이 없으면 네이버 ID로 임시 이메일 생성
                naver_id = naver_response.get("id")
                email = f"naver_{naver_id}@naver.user"
            
            # 표준화된 사용자 정보 반환
            user_info = {
                "email": email,
                "name": naver_response.get("name") or naver_response.get("nickname", email.split("@")[0]),
                "picture": naver_response.get("profile_image"),
                "naver_id": naver_response.get("id")
            }
            
            return user_info
            
        except requests.RequestException as e:
            raise HTTPException(
                status_code=500,
                detail=f"Naver 사용자 정보 요청 실패: {str(e)}"
            )
    
    @staticmethod
    def process_oauth_callback(code: str, state: str) -> Dict:
        """
        OAuth 콜백 전체 프로세스 처리
        
        Args:
            code: Authorization code
            state: CSRF 방지를 위한 state 값
            
        Returns:
            Dict: Naver 사용자 정보
        """
        # 1. Code → Access Token
        access_token = NaverOAuthService.exchange_code_for_token(code, state)
        
        # 2. Access Token → User Info
        user_info = NaverOAuthService.get_user_info(access_token)
        
        return user_info
