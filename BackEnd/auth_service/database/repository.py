"""
데이터베이스 Repository 레이어
데이터 접근 로직
"""

from sqlalchemy.orm import Session
from typing import Optional
from database.orm import User


class UserRepository:
    """사용자 데이터 접근 클래스"""
    
    @staticmethod
    def get_by_email(db: Session, email: str) -> Optional[User]:
        """
        이메일로 사용자 조회
        
        Args:
            db: 데이터베이스 세션
            email: 사용자 이메일
            
        Returns:
            User 객체 또는 None
        """
        return db.query(User).filter(
            User.email == email,
            User.is_deleted == False
        ).first()
