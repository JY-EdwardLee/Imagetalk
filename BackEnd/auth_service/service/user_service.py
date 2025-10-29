"""
사용자 관리 서비스
"""

from sqlalchemy.orm import Session
from database import User, UserRepository, SocialProvider
from typing import Dict, Tuple


class UserService:
    """사용자 비즈니스 로직"""
    
    @staticmethod
    def get_or_create_google_user(db: Session, google_user_info: Dict) -> Tuple[User, bool]:
        """
        Google 사용자 정보로 DB에서 조회 또는 생성
        
        Args:
            db: 데이터베이스 세션
            google_user_info: Google에서 받은 사용자 정보
            
        Returns:
            Tuple[User, bool]: (사용자 객체, 신규 생성 여부)
        """
        email = google_user_info.get("email")
        
        # 1. 기존 사용자 조회
        user = UserRepository.get_by_email(db, email)
        
        if user:
            # 기존 사용자 반환
            return user, False
        
        # 2. 신규 사용자 생성
        new_user = User(
            email=email,
            name=google_user_info.get("name", email.split("@")[0]),
            nickname=google_user_info.get("name", email.split("@")[0]),
            language="Korean",  # 기본값
            profile_image=google_user_info.get("picture"),
            social_provider=SocialProvider.google
        )
        
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        
        return new_user, True
    
    @staticmethod
    def get_or_create_kakao_user(db: Session, kakao_user_info: Dict) -> Tuple[User, bool]:
        """
        Kakao 사용자 정보로 DB에서 조회 또는 생성
        
        Args:
            db: 데이터베이스 세션
            kakao_user_info: Kakao에서 받은 사용자 정보
            
        Returns:
            Tuple[User, bool]: (사용자 객체, 신규 생성 여부)
        """
        email = kakao_user_info.get("email")
        
        # 1. 기존 사용자 조회
        user = UserRepository.get_by_email(db, email)
        
        if user:
            # 기존 사용자 반환
            return user, False
        
        # 2. 신규 사용자 생성
        new_user = User(
            email=email,
            name=kakao_user_info.get("name", email.split("@")[0]),
            nickname=kakao_user_info.get("name", email.split("@")[0]),
            language="Korean",  # 기본값
            profile_image=kakao_user_info.get("picture"),
            social_provider=SocialProvider.kakao
        )
        
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        
        return new_user, True
    
    @staticmethod
    def get_or_create_naver_user(db: Session, naver_user_info: Dict) -> Tuple[User, bool]:
        """
        Naver 사용자 정보로 DB에서 조회 또는 생성
        
        Args:
            db: 데이터베이스 세션
            naver_user_info: Naver에서 받은 사용자 정보
            
        Returns:
            Tuple[User, bool]: (사용자 객체, 신규 생성 여부)
        """
        email = naver_user_info.get("email")
        
        # 1. 기존 사용자 조회
        user = UserRepository.get_by_email(db, email)
        
        if user:
            # 기존 사용자 반환
            return user, False
        
        # 2. 신규 사용자 생성
        new_user = User(
            email=email,
            name=naver_user_info.get("name", email.split("@")[0]),
            nickname=naver_user_info.get("name", email.split("@")[0]),
            language="Korean",  # 기본값
            profile_image=naver_user_info.get("picture"),
            social_provider=SocialProvider.naver
        )
        
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        
        return new_user, True

