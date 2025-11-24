import enum
from typing import List

from sqlalchemy import Column, Integer, String, ForeignKey, BigInteger, DateTime, Enum, func, Boolean
from sqlalchemy.orm import relationship, backref

from schema.response import UserFriend
from .base import Base
from .canvas import CanvasCommentThread
from .friend import FriendStatus
from .project import Project
from .schedule import Schedule # Schedule이 relationship 전에 메모리에 먼저 로드되도록 import


class SocialProvider(str, enum.Enum):
    """소셜 로그인 제공자"""
    google = "google"
    kakao = "kakao"
    naver = "naver"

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
    social_id = Column(String(100), nullable=False)  # 소셜 제공자의 고유 ID
    is_deleted = Column(Boolean, default=False)

    # 친구 요청 내가 보낸 것
    friend_requests_sent = relationship(
        "Friend",
        foreign_keys="[Friend.requester_id]",
        back_populates="requester",
        lazy="select",
        cascade="all, delete-orphan"
    )

    # 친구 요청 내가 받은 것
    friend_requests_received = relationship(
        "Friend",
        foreign_keys="[Friend.receiver_id]",
        back_populates="receiver",
        cascade="all, delete-orphan"
    )


    # 실제 친구 관계 (ACCEPTED 상태인 친구들만)
    @property
    def friends(self) -> List[UserFriend]:
        return [
            UserFriend.model_validate({
                "friend_id":f.friend_id,
                "created_at": f.created_at,
                "friend": f.receiver,
                "status": f.status,
            })
            for f in self.friend_requests_sent if f.status == FriendStatus.ACCEPTED
        ] + [
            UserFriend.model_validate({
                "friend_id": f.friend_id,
                "created_at": f.created_at,
                "friend": f.requester,
                "status": f.status,
            })
            for f in self.friend_requests_received if f.status == FriendStatus.ACCEPTED
        ]

    @property
    def sent_requests(self) -> list["User"]:
        return [f.receiver for f in self.friend_requests_sent if f.status == FriendStatus.PENDING]

    @property
    def received_requests(self) -> list["User"]:
        return [f.requester for f in self.friend_requests_received if f.status == FriendStatus.PENDING]


    project_memberships = relationship(
        "ProjectMember",
        back_populates="user",
        lazy="select",  # 또는 "joined"
        cascade="all, delete-orphan"
    )

    invites_received = relationship(
        "ProjectInvite",
        foreign_keys="[ProjectInvite.receiver_id]",
        backref="receiver",
        lazy="select",
    )

    invites_requested = relationship(
        "ProjectInvite",
        foreign_keys="[ProjectInvite.sender_id]",
        back_populates="sender",
        lazy="select",
    )

    projects = relationship(
        "Project",
        secondary="project_members",  # 중간 테이블
        primaryjoin="User.user_id == ProjectMember.user_id",
        secondaryjoin="ProjectMember.project_id == Project.project_id",
        viewonly=True,
        lazy="select"
    )


    schedules = relationship(
        "Schedule",
        back_populates="user",
        lazy="select",
    )

    schedules_attending = relationship(
        "Schedule",
        secondary="schedule_attendee",
        viewonly=True,
        primaryjoin="User.user_id == ScheduleAttendee.user_id",
        secondaryjoin="Schedule.schedule_id == ScheduleAttendee.schedule_id",
        back_populates="attendees",
        foreign_keys="[ScheduleAttendee.user_id, ScheduleAttendee.schedule_id]",
        lazy="select"
    )

    medias = relationship("MediaFile", back_populates="uploader", lazy="select")

    attendee = relationship("ScheduleAttendee", back_populates="user")

    layer_comment = relationship("CanvasLayerComment", back_populates="user")

    threads = relationship("CanvasCommentThread", back_populates="user")

    notifications = relationship("Notification", back_populates="user")


