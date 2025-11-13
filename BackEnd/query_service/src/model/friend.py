import enum

from sqlalchemy.orm import relationship

from .base import Base

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, BigInteger, Enum, func, UniqueConstraint

class FriendStatus(str, enum.Enum):
    """친구 요청 상태"""
    PENDING = "PENDING"
    ACCEPTED = "ACCEPTED"

class Friend(Base):
    """친구 관계 모델"""

    __tablename__ = "friends"

    friend_id = Column(BigInteger, primary_key=True, autoincrement=True)
    requester_id = Column(BigInteger, ForeignKey('users.user_id', ondelete='CASCADE'), nullable=False)
    receiver_id = Column(BigInteger, ForeignKey('users.user_id', ondelete='CASCADE'), nullable=False)
    status = Column(Enum(FriendStatus), default=FriendStatus.PENDING, nullable=False)
    created_at = Column(DateTime, default=func.now())

    requester = relationship("User", foreign_keys="[Friend.requester_id]" ,back_populates="friend_requests_sent")
    receiver = relationship("User", foreign_keys="[Friend.receiver_id]", back_populates="friend_requests_received")

    # 중복 친구 요청 방지
    __table_args__ = (
        UniqueConstraint('requester_id', 'receiver_id', name='unique_friend'),
    )

    def __repr__(self):
        return f"<Friend(friend_id={self.friend_id}, requester_id={self.requester_id}, receiver_id={self.receiver_id}, status={self.status})>"