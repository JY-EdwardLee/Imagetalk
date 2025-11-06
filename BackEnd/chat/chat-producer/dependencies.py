"""
JWT 토큰 검증 의존성 함수
=========================

MSA 구조: 각 서비스는 독립적으로 JWT 토큰을 검증합니다.
- auth_service와 동일한 SECRET_KEY와 ALGORITHM을 환경변수로 공유
- 서비스 간 직접 import 없이 독립적으로 동작
"""

from fastapi import Header, HTTPException, Cookie
from typing import Optional
from pathlib import Path
import jwt
import os
from dotenv import load_dotenv
import logging

logger = logging.getLogger(__name__)

# 환경변수 로드
env_path = Path(__file__).parent / ".env"
if env_path.exists():
    load_dotenv(env_path)

# JWT 설정 (auth_service와 동일한 환경변수 사용)
# MSA: 각 서비스는 독립적으로 환경변수에서 SECRET_KEY를 읽음
SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = os.getenv("ALGORITHM", "HS256")

def verify_token(token: str):
    """
    JWT 토큰 검증 (MSA: 독립적인 구현)
    
    auth_service와 동일한 검증 로직이지만, 각 서비스에서 독립적으로 구현합니다.
    공통점: SECRET_KEY와 ALGORITHM을 환경변수로 공유
    
    Args:
        token: JWT 토큰 문자열
        
    Returns:
        dict: 토큰에 포함된 데이터 (user_id, exp 등)
        None: 토큰이 유효하지 않거나 만료된 경우
    """
    logger.info(f"🔐 JWT 토큰 검증 시작 (토큰 길이: {len(token) if token else 0})")
    
    if not SECRET_KEY:
        logger.error("❌ SECRET_KEY가 설정되지 않았습니다.")
        return None
    
    logger.debug(f"🔑 SECRET_KEY 존재: {bool(SECRET_KEY)}, ALGORITHM: {ALGORITHM}")
    
    try:
        # 토큰 디코딩
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )
        
        logger.info(f"✅ JWT 토큰 디코딩 성공: user_id={payload.get('user_id')}, type={payload.get('type')}, exp={payload.get('exp')}")
        
        # 토큰 타입 확인
        if payload.get("type") != "access":
            logger.warning(f"⚠️ 토큰 타입 불일치: {payload.get('type')} (기대값: access)")
            return None
        
        logger.info(f"✅ JWT 토큰 검증 완료: user_id={payload.get('user_id')}")
        return payload
        
    except jwt.ExpiredSignatureError:
        logger.warning("⚠️ JWT 토큰 만료됨")
        return None
    except jwt.InvalidTokenError as e:
        logger.warning(f"⚠️ 유효하지 않은 JWT 토큰: {e}")
        return None
    except Exception as e:
        logger.error(f"❌ JWT 토큰 검증 오류: {e}")
        return None


async def get_current_user_id(
    authorization: Optional[str] = Header(None),
    access_token: Optional[str] = Cookie(None)
) -> int:
    """
    JWT 토큰에서 user_id 추출
    Authorization 헤더 또는 Cookie에서 토큰을 받을 수 있습니다.
    
    Args:
        authorization: Authorization 헤더 (Bearer token)
        access_token: Cookie에서 자동으로 추출된 토큰
        
    Returns:
        int: 사용자 ID
        
    Raises:
        HTTPException: 인증 실패 시
    """
    token = None
    token_source = None
    
    # 1. Authorization 헤더에서 토큰 추출 (우선순위)
    if authorization and authorization.startswith("Bearer "):
        token = authorization.split(" ")[1]
        token_source = "Authorization Header"
        logger.info("🔐 Authorization 헤더에서 토큰 추출")
    # 2. Cookie에서 토큰 추출
    elif access_token:
        token = access_token
        token_source = "Cookie"
        logger.info("🍪 Cookie에서 토큰 추출")
    
    if not token:
        logger.warning("⚠️ 토큰이 없습니다.")
        raise HTTPException(
            status_code=401,
            detail="인증이 필요합니다. Authorization 헤더 또는 Cookie에 토큰을 포함해주세요."
        )
    
    logger.info(f"🔐 토큰 검증 시작 (출처: {token_source}, 토큰 길이: {len(token)})")
    
    # JWT 토큰 검증
    payload = verify_token(token)
    
    if not payload:
        logger.error("❌ 토큰 검증 실패")
        raise HTTPException(
            status_code=401,
            detail="유효하지 않거나 만료된 토큰입니다."
        )
    
    # user_id 추출
    user_id = payload.get("user_id")
    
    if not user_id:
        logger.error("❌ 토큰에 user_id가 없습니다.")
        raise HTTPException(
            status_code=401,
            detail="토큰에 사용자 정보가 없습니다."
        )
    
    try:
        user_id_int = int(user_id)
        logger.info(f"✅ 사용자 인증 성공: user_id={user_id_int}")
        return user_id_int
    except (ValueError, TypeError):
        logger.error(f"❌ user_id 변환 실패: {user_id}")
        raise HTTPException(
            status_code=401,
            detail="사용자 ID가 올바르지 않습니다."
        )
