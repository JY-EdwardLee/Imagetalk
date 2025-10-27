"""
인증 서비스 (비즈니스 로직)
"""

from sqlalchemy.orm import Session
from fastapi import HTTPException
from database import UserRepository
from database.orm import User
from security import create_access_token


class AuthService:
    """인증 서비스"""
    
    @staticmethod
    def login(email: str, db: Session) -> tuple[str, User]:
        """
        Test Login - 이메일로 로그인
        
        Args:
            email: 사용자 이메일
            db: 데이터베이스 세션
            
        Returns:
            tuple[str, User]: (access_token, user)
            
        Raises:
            HTTPException: 사용자를 찾을 수 없는 경우
        """
        # 1. DB에서 사용자 조회
        user = UserRepository.get_by_email(db, email)
        
        # 2. 사용자 없으면 에러
        if not user:
            raise HTTPException(
                status_code=401,
                detail="등록되지 않은 이메일입니다."
            )
        
        # 3. Access Token 발급 (user_id 포함, 24시간 유효)
        access_token = create_access_token(
            data={"user_id": user.user_id},
            expires_hours=24
        )
        
        return access_token, user

