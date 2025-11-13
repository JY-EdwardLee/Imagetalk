from sqlalchemy import Column, Integer, BigInteger, String, Boolean, Text, DateTime, \
    Enum as SQLEnum, UniqueConstraint, func, ForeignKey
from sqlalchemy.orm import relationship, backref

from .base import Base
import enum


class MemberRole(str, enum.Enum):
    OWNER = 'OWNER'
    MEMBER = 'MEMBER'


class InviteStatus(str, enum.Enum):
    PENDING = 'PENDING'
    ACCEPTED = 'ACCEPTED'
    REJECTED = 'REJECTED'


class Project(Base):
    """프로젝트 모델"""
    __tablename__ = "projects"

    project_id = Column(BigInteger, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    is_private = Column(Boolean, default=False)
    max_members = Column(Integer, default=10)
    owner_id = Column(BigInteger, nullable=False)
    invite_url = Column(String(255), nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    member_count = Column(Integer, nullable=False, default=0)

    medias = relationship("MediaFile", back_populates="project")

    schedules = relationship(
        "Schedule",
        back_populates="project",
    )
    project_members = relationship("ProjectMember", back_populates="project", lazy="select")
    messages = relationship("Message", back_populates="project",
                            order_by="Message.created_at.asc()",
                            lazy="select")

    project_invites = relationship("ProjectInvite", back_populates="project", lazy="select")


class ProjectMember(Base):
    """프로젝트 멤버 모델"""
    __tablename__ = "project_members"

    project_member_id = Column(BigInteger, primary_key=True, autoincrement=True)
    project_id = Column(BigInteger, ForeignKey('projects.project_id'), nullable=False,)
    user_id = Column(BigInteger, ForeignKey('users.user_id'), nullable=False)
    role = Column(SQLEnum(MemberRole), default=MemberRole.MEMBER)
    joined_at = Column(DateTime, server_default=func.now())

    project = relationship("Project", back_populates="project_members", lazy="select")
    user = relationship("User", back_populates="project_memberships", lazy="select")

    __table_args__ = (
        UniqueConstraint('project_id', 'user_id', name='unique_project_user'),
    )


class ProjectInvite(Base):
    """프로젝트 초대 모델"""
    __tablename__ = "project_invites"

    invite_id = Column(BigInteger, primary_key=True, autoincrement=True)
    project_id = Column(BigInteger, ForeignKey('projects.project_id') ,nullable=False)
    sender_id = Column(BigInteger, ForeignKey('users.user_id') ,nullable=False)
    receiver_id = Column(BigInteger, ForeignKey('users.user_id'), nullable=False)
    status = Column(SQLEnum(InviteStatus), default=InviteStatus.PENDING)
    created_at = Column(DateTime, server_default=func.now())

    project = relationship("Project", back_populates="project_invites", lazy="select")
    sender = relationship("User", foreign_keys="[ProjectInvite.sender_id]", back_populates="invites_requested", lazy="select")