"""
FastAPI 의존성 함수들
"""

from fastapi import Cookie, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import Optional
from database import get_db, UserRepository
from database.orm import User
from security import verify_token


async def get_current_user(
    access_token: Optional[str] = Cookie(None),
    db: Session = Depends(get_db)
) -> User:
    """
    현재 로그인한 사용자 조회 (HttpOnly Cookie)
    
    Args:
        access_token: Cookie에서 자동으로 추출
        db: 데이터베이스 세션
        
    Returns:
        User: 현재 사용자
        
    Raises:
        HTTPException: 인증 실패 시
    """
    if not access_token:
        raise HTTPException(
            status_code=401,
            detail="로그인이 필요합니다."
        )
    
    # JWT 토큰 검증
    payload = verify_token(access_token)
    
    if not payload:
        raise HTTPException(
            status_code=401,
            detail="유효하지 않거나 만료된 토큰입니다."
        )
    
    user_id = payload.get("user_id")
    
    if not user_id:
        raise HTTPException(
            status_code=401,
            detail="토큰에 사용자 정보가 없습니다."
        )
    
    # DB에서 사용자 조회
    user = UserRepository.get_by_email(db, str(user_id))  # 임시: email로 조회
    
    if not user:
        raise HTTPException(
            status_code=404,
            detail="사용자를 찾을 수 없습니다."
        )
    
    return user

