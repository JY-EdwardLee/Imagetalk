"""
친구 관계 모델
==============

친구 요청, 수락, 거절, 차단 등의 친구 관계를 관리합니다.
"""

from sqlalchemy import Column, BigInteger, DateTime, func, Enum as SQLEnum
from sqlalchemy.ext.declarative import declarative_base
import enum

Base = declarative_base()

class FriendStatus(str, enum.Enum):
    """친구 상태"""
    PENDING = 'PENDING'    # 대기 중
    ACCEPTED = 'ACCEPTED'  # 수락됨
    REJECTED = 'REJECTED'  # 거절됨
    BLOCKED = 'BLOCKED'    # 차단됨

class Friend(Base):
    """친구 관계 모델"""
    __tablename__ = "friends"
    
    friend_id = Column(BigInteger, primary_key=True, autoincrement=True)
    requester_id = Column(BigInteger, nullable=False, index=True)
    receiver_id = Column(BigInteger, nullable=False, index=True)
    status = Column(SQLEnum(FriendStatus), default=FriendStatus.PENDING)
    created_at = Column(DateTime, server_default=func.now())
    
    def __repr__(self):
        return f"<Friend(friend_id={self.friend_id}, requester_id={self.requester_id}, receiver_id={self.receiver_id}, status={self.status})>"
