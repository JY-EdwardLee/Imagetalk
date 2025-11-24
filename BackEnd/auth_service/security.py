"""
보안 관련 유틸리티
JWT 토큰 생성 및 검증
"""

from datetime import datetime, timedelta
from typing import Optional, Dict
import jwt
import secrets
# 두 가지 실행 환경을 모두 지원하는 조건부 import
try:
    # auth_service 폴더에서 직접 실행할 때
    from config import settings
except ImportError:
    # BackEnd 폴더에서 alembic 등으로 실행할 때
    from auth_service.config import settings


def create_access_token(data: dict, expires_hours: int = 24) -> str:
    """
    Access Token 생성
    
    Args:
        data: 토큰에 포함할 데이터 (user_id, email 등)
        expires_hours: 토큰 유효시간 (시간 단위)
        
    Returns:
        str: JWT Access Token
    """
    to_encode = data.copy()
    
    # 만료 시간 설정
    expire = datetime.utcnow() + timedelta(hours=expires_hours)
    to_encode.update({
        "exp": expire,
        "iat": datetime.utcnow(),  # 발급 시간
        "type": "access"
    })
    
    # JWT 토큰 생성
    encoded_jwt = jwt.encode(
        to_encode,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM
    )
    
    return encoded_jwt


def verify_token(token: str) -> Optional[Dict]:
    """
    JWT 토큰 검증 및 디코딩
    
    Args:
        token: JWT 토큰 문자열
        
    Returns:
        dict: 토큰에 포함된 데이터 (user_id, email, exp 등)
        None: 토큰이 유효하지 않거나 만료된 경우
    """
    try:
        # 토큰 디코딩
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM]
        )
        
        # 토큰 타입 확인
        if payload.get("type") != "access":
            return None
        
        return payload
        
    except jwt.ExpiredSignatureError:
        # 토큰 만료
        return None
    except jwt.InvalidTokenError:
        # 유효하지 않은 토큰
        return None
    except Exception:
        # 기타 오류
        return None


def get_token_expiration(token: str) -> Optional[datetime]:
    """
    토큰의 만료 시간 조회
    
    Args:
        token: JWT 토큰 문자열
        
    Returns:
        datetime: 토큰 만료 시간
        None: 토큰이 유효하지 않은 경우
    """
    payload = verify_token(token)
    
    if not payload:
        return None
    
    exp_timestamp = payload.get("exp")
    if exp_timestamp:
        return datetime.fromtimestamp(exp_timestamp)
    
    return None


def create_refresh_token(user_id: int) -> str:
    """
    Refresh Token 생성 (랜덤 문자열)
    
    Args:
        user_id: 사용자 ID
        
    Returns:
        str: Refresh Token (안전한 랜덤 문자열)
    """
    # 64바이트 랜덤 문자열 생성 (URL-safe)
    random_token = secrets.token_urlsafe(64)
    
    # user_id와 타임스탬프를 포함하여 고유성 보장
    timestamp = datetime.utcnow().timestamp()
    refresh_token = f"{user_id}_{int(timestamp)}_{random_token}"
    
    return refresh_token


def verify_refresh_token(token: str) -> Optional[int]:
    """
    Refresh Token에서 user_id 추출
    
    Args:
        token: Refresh Token 문자열
        
    Returns:
        int: user_id
        None: 토큰 형식이 잘못된 경우
    """
    try:
        # 토큰 형식: {user_id}_{timestamp}_{random}
        parts = token.split("_", 2)
        if len(parts) >= 3:
            return int(parts[0])
        return None
    except (ValueError, IndexError):
        return None


def get_refresh_token_expiration() -> datetime:
    """
    Refresh Token 만료 시간 계산
    
    Returns:
        datetime: 현재 시간 + 7일
    """
    return datetime.utcnow() + timedelta(days=7)

