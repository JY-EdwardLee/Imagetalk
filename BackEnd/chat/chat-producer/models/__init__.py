"""
SQLAlchemy 모델들
================

데이터베이스 테이블과 매핑되는 ORM 모델들을 정의합니다.
"""

# 채팅 모델 (삭제됨 - 실제로는 Project, Message 모델 사용)

# 사용자 모델
from .user import User, UserToken

# 프로젝트 모델
from .project import Project, ProjectMember, ProjectInvite

# 메시지 모델
from .message import Message, MessageMention

# 캔버스 모델
from .canvas import (
    MediaFile, CanvasRoom, CanvasLayer, 
    CanvasLayerObject, CanvasLayerComment, CanvasCommentThread,
    ObjectType
)

# 친구 모델
from .friend import Friend, FriendStatus

# 스케줄 모델
from .schedule import Schedule

# 알림 모델
from .notification import Notification, NotificationType

__all__ = [
    # 사용자
    "User",
    "UserToken", 
    # 프로젝트 (채팅방 역할)
    "Project",
    "ProjectMember",
    "ProjectInvite",
    # 메시지 (채팅 메시지)
    "Message",
    "MessageMention",
    # 캔버스
    "MediaFile",
    "CanvasRoom",
    "CanvasLayer",
    "CanvasLayerObject",
    "CanvasLayerComment",
    "CanvasCommentThread",
    "ObjectType",
    # 친구
    "Friend",
    "FriendStatus",
    # 스케줄
    "Schedule",
    # 알림
    "Notification",
    "NotificationType",
]

