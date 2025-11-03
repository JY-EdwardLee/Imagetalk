from datetime import datetime
from typing import List

from pydantic import BaseModel, ConfigDict

from model.friend import FriendStatus
from model.project import MemberRole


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