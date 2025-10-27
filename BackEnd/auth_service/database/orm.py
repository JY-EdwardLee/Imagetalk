"""
SQLAlchemy ORM 모델
"""

from sqlalchemy import Column, BigInteger, String, DateTime, Boolean, Enum
from sqlalchemy.sql import func
from sqlalchemy.ext.declarative import declarative_base
import enum

# Base 클래스
Base = declarative_base()

class SocialProvider(str, enum.Enum):
    """소셜 로그인 제공자"""
    google = "google"


class User(Base):
    """사용자 모델"""
    
    __tablename__ = "users"
    
    user_id = Column(BigInteger, primary_key=True, autoincrement=True)
    email = Column(String(100), nullable=False, unique=True)
    name = Column(String(50), nullable=False)
    nickname = Column(String(50), nullable=False)
    language = Column(String(50), nullable=False)
    profile_image = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    social_provider = Column(Enum(SocialProvider), nullable=False)
    is_deleted = Column(Boolean, default=False)
    
    def __repr__(self):
        return f"<User(user_id={self.user_id}, email={self.email}, nickname={self.nickname})>"
    
    def to_dict(self):
        """모델을 딕셔너리로 변환"""
        return {
            "user_id": self.user_id,
            "email": self.email,
            "name": self.name,
            "nickname": self.nickname,
            "language": self.language,
            "profile_image": self.profile_image,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "social_provider": self.social_provider.value if self.social_provider else None,
            "is_deleted": self.is_deleted
        }

