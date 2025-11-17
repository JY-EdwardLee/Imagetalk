"""
데이터베이스 Repository 레이어
데이터 접근 로직
"""
from sqlalchemy import delete
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime
from .orm import User, UserToken, SocialProvider, Friend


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
    
    @staticmethod
    def get_by_id(db: Session, user_id: int) -> Optional[User]:
        """
        user_id로 사용자 조회
        
        Args:
            db: 데이터베이스 세션
            user_id: 사용자 ID
            
        Returns:
            User 객체 또는 None
        """
        return db.query(User).filter(
            User.user_id == user_id,
            User.is_deleted == False
        ).first()
    
    @staticmethod
    def get_by_social_account(db: Session, social_provider: SocialProvider, social_id: str) -> Optional[User]:
        """
        소셜 계정으로 사용자 조회
        
        Args:
            db: 데이터베이스 세션
            social_provider: 소셜 로그인 제공자 (google, kakao, naver)
            social_id: 소셜 제공자의 고유 ID
            
        Returns:
            User 객체 또는 None
        """
        return db.query(User).filter(
            User.social_provider == social_provider,
            User.social_id == social_id,
            User.is_deleted == False
        ).first()
    
    @staticmethod
    def update_email(db: Session, user_id: int, new_email: str) -> Optional[User]:
        """
        사용자 이메일 업데이트
        
        Args:
            db: 데이터베이스 세션
            user_id: 사용자 ID
            new_email: 새 이메일 주소
            
        Returns:
            업데이트된 User 객체 또는 None
        """
        user = db.query(User).filter(
            User.user_id == user_id,
            User.is_deleted == False
        ).first()
        
        if user:
            user.email = new_email
            db.commit()
            db.refresh(user)
            return user
        return None
    
    @staticmethod
    def update_by_id(
        db: Session, 
        user_id: int, 
        email: Optional[str] = None,
        nickname: Optional[str] = None,
        language: Optional[str] = None,
        profile_image: Optional[str] = None
    ) -> Optional[User]:
        """
        사용자 정보 업데이트
        
        Args:
            db: 데이터베이스 세션
            user_id: 사용자 ID
            email: 이메일 주소 (선택)
            nickname: 닉네임 (선택)
            language: 언어 설정 (선택)
            profile_image: 프로필 이미지 URL (선택)
            
        Returns:
            업데이트된 User 객체 또는 None
        """
        user = db.query(User).filter(
            User.user_id == user_id,
            User.is_deleted == False
        ).first()
        
        if not user:
            return None
        
        # 제공된 필드만 업데이트
        if email is not None:
            user.email = email
        if nickname is not None:
            user.nickname = nickname
        if language is not None:
            user.language = language
        if profile_image is not None:
            user.profile_image = profile_image
        
        db.commit()
        db.refresh(user)
        return user
    
    @staticmethod
    def delete_by_id(db: Session, user_id: int) -> bool:
        """
        사용자 삭제 (Hard Delete)
        
        Args:
            db: 데이터베이스 세션
            user_id: 사용자 ID
            
        Returns:
            bool: 성공 여부
        """
        user = db.query(User).filter(
            User.user_id == user_id
        ).first()
        
        if not user:
            return False

        # Soft Delete
        user.is_deleted = True
        db.commit()
        db.refresh(user)
        return True

        # Hard Delete (FK ondelete='CASCADE'에 따라 연관 레코드 정리)
        # db.delete(user)
        # db.commit()
        # return True

    @staticmethod
    def delete_user_friends_by_user_id(db: Session, user_id: int) -> bool:
        db.execute(delete(Friend).where((Friend.requester_id == user_id) | (Friend.receiver_id == user_id)))
        db.commit()



class UserTokenRepository:
    """사용자 토큰 데이터 접근 클래스"""
    
    @staticmethod
    def create_or_update(db: Session, user_id: int, refresh_token: str, expired_at: datetime) -> UserToken:
        """
        Refresh Token 생성 또는 업데이트
        사용자당 하나의 Refresh Token만 유지 (기존 토큰 삭제 후 새로 생성)
        
        Args:
            db: 데이터베이스 세션
            user_id: 사용자 ID
            refresh_token: Refresh Token 문자열
            expired_at: 만료 시간
            
        Returns:
            UserToken 객체
        """
        # 기존 토큰 삭제
        db.query(UserToken).filter(UserToken.user_id == user_id).delete()
        
        # 새 토큰 생성
        user_token = UserToken(
            user_id=user_id,
            refresh_token=refresh_token,
            expired_at=expired_at
        )
        db.add(user_token)
        db.commit()
        db.refresh(user_token)
        return user_token
    
    @staticmethod
    def get_by_token(db: Session, refresh_token: str) -> Optional[UserToken]:
        """
        Refresh Token으로 조회
        
        Args:
            db: 데이터베이스 세션
            refresh_token: Refresh Token 문자열
            
        Returns:
            UserToken 객체 또는 None
        """
        return db.query(UserToken).filter(
            UserToken.refresh_token == refresh_token,
            UserToken.expired_at > datetime.utcnow()
        ).first()
    
    @staticmethod
    def delete_by_token(db: Session, refresh_token: str) -> bool:
        """
        Refresh Token 삭제 (로그아웃)
        
        Args:
            db: 데이터베이스 세션
            refresh_token: Refresh Token 문자열
            
        Returns:
            bool: 성공 여부
        """
        user_token = db.query(UserToken).filter(
            UserToken.refresh_token == refresh_token
        ).first()
        
        if user_token:
            db.delete(user_token)
            db.commit()
            return True
        return False
    
    @staticmethod
    def delete_all_user_tokens(db: Session, user_id: int) -> int:
        """
        특정 사용자의 모든 Refresh Token 삭제
        
        Args:
            db: 데이터베이스 세션
            user_id: 사용자 ID
            
        Returns:
            int: 삭제된 토큰 개수
        """
        count = db.query(UserToken).filter(
            UserToken.user_id == user_id
        ).delete()
        db.commit()
        return count
    
    @staticmethod
    def delete_expired_tokens(db: Session) -> int:
        """
        만료된 Refresh Token 삭제 (정리 작업)
        
        Args:
            db: 데이터베이스 세션
            
        Returns:
            int: 삭제된 토큰 개수
        """
        count = db.query(UserToken).filter(
            UserToken.expired_at < datetime.utcnow()
        ).delete()
        db.commit()
        return count

