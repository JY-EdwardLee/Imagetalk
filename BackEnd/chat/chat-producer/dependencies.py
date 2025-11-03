"""
JWT 토큰 검증 의존성 함수
=========================

auth_service의 security.py를 활용하여 JWT 토큰을 검증합니다.
"""

from fastapi import Header, HTTPException
from typing import Optional
import jwt
import os
from dotenv import load_dotenv
from pathlib import Path

# .env 파일 로드 (서비스 루트 고정)
load_dotenv(Path(__file__).parent / ".env")

# JWT 설정 (auth_service와 동일한 값 사용)
SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-here")
ALGORITHM = os.getenv("ALGORITHM", "HS256")


async def get_current_user_id(authorization: Optional[str] = Header(None)) -> int:
    """
    JWT 토큰에서 user_id 추출
    
    Args:
        authorization: Authorization 헤더 (Bearer token)
        
    Returns:
        int: 사용자 ID
        
    Raises:
        HTTPException: 인증 실패 시
    """
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Authorization 헤더가 필요합니다. Bearer token을 포함해주세요."
        )
    
    # Bearer 토큰 추출
    token = authorization.split(" ")[1]
    
    try:
        # JWT 토큰 검증 및 디코딩
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )
        
        # 토큰 타입 확인
        if payload.get("type") != "access":
            raise HTTPException(
                status_code=401,
                detail="유효하지 않은 토큰 타입입니다."
            )
        
        # user_id 추출
        user_id = payload.get("user_id")
        
        if not user_id:
            raise HTTPException(
                status_code=401,
                detail="토큰에 사용자 정보가 없습니다."
            )
        
        return int(user_id)
        
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=401,
            detail="토큰이 만료되었습니다. 다시 로그인해주세요."
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=401,
            detail="유효하지 않은 토큰입니다."
        )
    except ValueError:
        raise HTTPException(
            status_code=401,
            detail="사용자 ID가 올바르지 않습니다."
        )
    except Exception as e:
        raise HTTPException(
            status_code=401,
            detail=f"토큰 검증 실패: {str(e)}"
        )
