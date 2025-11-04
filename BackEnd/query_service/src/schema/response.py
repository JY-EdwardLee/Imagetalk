from datetime import datetime
from typing import List

from pydantic import BaseModel, ConfigDict

from model.friend import FriendStatus
from model.message import MessageType
from model.project import MemberRole
from model.user import User
from repository.media import MediaRepository


class UserResponse(BaseModel):
    """사용자 정보 응답"""
    user_id: int
    email: str
    name: str
    nickname: str
    language: str
    profile_image: str | None
    social_provider: str

    model_config = ConfigDict(from_attributes=True)

class UserWithFriendsResponse(UserResponse):
    friends: List[UserResponse]

    model_config = ConfigDict(from_attributes=True)

class ProjectMembershipInfo(BaseModel):
    role: MemberRole
    joined_at: datetime

class ProjectResponse(BaseModel):
    project_id: int
    name: str
    description: str
    is_private: bool
    max_members: int
    owner_id: int
    invite_url: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class UserProjectsResponse(BaseModel):
    user_id: int
    projects: List[ProjectResponse]

    model_config = ConfigDict(from_attributes=True)


class ScheduleResponse(BaseModel):
    id: int
    project_id: int
    user_id: int
    name: str
    color: str
    description: str | None
    start_date: datetime
    end_date: datetime
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UserSchedulesResponse(BaseModel):
    user_id: int
    schedules: List[ScheduleResponse]

    model_config = ConfigDict(from_attributes=True)


# 사용할 일이 있을지는 모르겠으나 일단 만들어 둠.
class FriendResponse(BaseModel):
    friend_id: int
    requester_id: int
    receiver_id: int
    status: FriendStatus
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ProjectMemberResponse(BaseModel):
    user: UserResponse | None
    project_member_id: int
    project_id: int
    user_id: int
    role: MemberRole
    joined_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ProjectWithMembersResponse(ProjectResponse):
    project_members: List[ProjectMemberResponse]

    model_config = ConfigDict(from_attributes=True)

class MediaFileResponse(BaseModel):
    id: int
    project_id: int
    message_id: int
    uploader_id: int
    file_name: str
    file_url: str
    version: int
    created_at: datetime
    updated_at: datetime
    tag: str | None

    model_config = ConfigDict(from_attributes=True)


class MessageResponse(BaseModel):
    user: UserResponse | None
    media: MediaFileResponse | None
    message_id: int
    project_id: int
    sender_id: int
    content: str
    message_type: MessageType
    reply_to: int | None
    is_deleted: bool
    is_updated: bool
    created_at: datetime
    updated_at: datetime
    canvas_id: int

    model_config = ConfigDict(from_attributes=True)


class ProjectMessagesResponse(BaseModel):
    project_id: int
    messages: List[MessageResponse]

    model_config = ConfigDict(from_attributes=True)