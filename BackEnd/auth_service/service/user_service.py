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
        google_id = google_user_info.get("google_id")
        
        # 1. 소셜 계정으로 기존 사용자 조회 (social_provider + social_id)
        user = UserRepository.get_by_social_account(db, SocialProvider.google, google_id)
        
        if user:
            # 기존 사용자 반환 (이메일이 변경되었을 수 있으므로 업데이트)
            if user.email != email:
                user.email = email
                db.commit()
                db.refresh(user)
            return user, False
        
        # 2. 신규 사용자 생성
        new_user = User(
            email=email,
            name=google_user_info.get("name", email.split("@")[0]),
            nickname=google_user_info.get("name", email.split("@")[0]),
            language="Korean",  # 기본값
            profile_image=google_user_info.get("picture"),
            social_provider=SocialProvider.google,
            social_id=google_id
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
        kakao_id = str(kakao_user_info.get("kakao_id"))
        
        # 1. 소셜 계정으로 기존 사용자 조회 (social_provider + social_id)
        user = UserRepository.get_by_social_account(db, SocialProvider.kakao, kakao_id)
        
        if user:
            # 기존 사용자 반환 (이메일이 변경되었을 수 있으므로 업데이트)
            if email and user.email != email:
                user.email = email
                db.commit()
                db.refresh(user)
            return user, False
        
        # 2. 신규 사용자 생성
        # 이메일이 없는 경우 kakao_id로 임시 이메일 생성
        if not email:
            email = f"kakao_{kakao_id}@kakao.user"
        
        new_user = User(
            email=email,
            name=kakao_user_info.get("name", email.split("@")[0]),
            nickname=kakao_user_info.get("name", email.split("@")[0]),
            language="Korean",  # 기본값
            profile_image=kakao_user_info.get("picture"),
            social_provider=SocialProvider.kakao,
            social_id=kakao_id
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
        naver_id = naver_user_info.get("naver_id")
        
        # 1. 소셜 계정으로 기존 사용자 조회 (social_provider + social_id)
        user = UserRepository.get_by_social_account(db, SocialProvider.naver, naver_id)
        
        if user:
            # 기존 사용자 반환 (이메일이 변경되었을 수 있으므로 업데이트)
            if user.email != email:
                user.email = email
                db.commit()
                db.refresh(user)
            return user, False
        
        # 2. 신규 사용자 생성
        new_user = User(
            email=email,
            name=naver_user_info.get("name", email.split("@")[0]),
            nickname=naver_user_info.get("name", email.split("@")[0]),
            language="Korean",  # 기본값
            profile_image=naver_user_info.get("picture"),
            social_provider=SocialProvider.naver,
            social_id=naver_id
        )
        
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        
        return new_user, True

