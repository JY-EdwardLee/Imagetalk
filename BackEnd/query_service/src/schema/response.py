import json
from dataclasses import Field
from datetime import datetime
from typing import List, Optional, Dict

from pydantic import BaseModel, ConfigDict, field_validator

from model.friend import FriendStatus
from model.message import MessageType
from model.notification import NotificationType
from model.project import MemberRole, InviteStatus
from repository.media import MediaRepository


class UserResponse(BaseModel):
    """사용자 정보 응답"""
    user_id: int
    email: str
    name: str
    nickname: str
    language: str
    profile_image: str | None = None
    social_provider: str

    model_config = ConfigDict(from_attributes=True)

class UserFriend(BaseModel):
    friend_id: int
    status: FriendStatus
    created_at: datetime
    friend: UserResponse | None

    model_config = ConfigDict(from_attributes=True)


class UserFriendsResponse(BaseModel):
    user_id: int
    friend_count: int
    friends: List[UserFriend]

    model_config = ConfigDict(from_attributes=True)


class Notification(BaseModel):
    notification_id: int
    user_id: int
    type: NotificationType
    title: str
    content: str
    related_id: int
    is_read: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class UserNotificationsResponse(BaseModel):
    user_id: int
    notifications: List[Notification]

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
    invite_url: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ProjectSummaryResponse(BaseModel):
    project_id: int
    project_name: str
    project_description: str
    is_private: bool
    max_members: int
    owner_id: int
    member_count: int
    last_message : str | None = None
    last_message_created_at: datetime | None = None
    has_image : bool
    unread_count : int | None = None
    joined_at: datetime
    profile_images: List[str] | None = None

    model_config = ConfigDict(from_attributes=True)


class UserProjectsResponse(BaseModel):
    user_id: int
    projects: List[ProjectSummaryResponse]
    total_count: int

    model_config = ConfigDict(from_attributes=True)


class ScheduleResponse(BaseModel):
    schedule_id: int | None = None
    project_id: int | None = None
    user_id: int | None = None
    name: str | None = None
    color: str | None = None
    description: str | None = None
    start_date: datetime | None = None
    end_date: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class ProjectSchedulesResponse(BaseModel):
    project_id: int
    schedules: List[ScheduleResponse] | None = None

    model_config = ConfigDict(from_attributes=True)


class ScheduleAttendeeResponse(BaseModel):
    schedule_id: int
    user_id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ScheduleWithAttendeesResponse(ScheduleResponse):
    attendees: List[UserResponse] | None = None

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


class FriendWithUserInfoResponse(BaseModel):
    user_id: int
    email: str
    name: str
    nickname: str
    language: str
    profile_image: str | None = None
    social_provider: str
    model_config = ConfigDict(from_attributes=True)


class ReceivedFriendRequestResponse(BaseModel):
    requester: FriendWithUserInfoResponse
    friend_id: int
    status: FriendStatus
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class UserReceivedFriendRequestsResponse(BaseModel):
    user_id: int
    received_requests: List[ReceivedFriendRequestResponse]
    model_config = ConfigDict(from_attributes=True)


class RequestedFriendRequestResponse(BaseModel):
    receiver: FriendWithUserInfoResponse
    friend_id: int
    status: FriendStatus
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class UserRequestedFriendRequestsResponse(BaseModel):
    user_id: int
    requested_requests: List[RequestedFriendRequestResponse]
    model_config = ConfigDict(from_attributes=True)


class ProjectMemberResponse(BaseModel):
    user: UserResponse | None = None
    role: MemberRole
    joined_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ProjectWithMembersResponse(BaseModel):
    project_id : int
    member_count: int
    project_members: List[ProjectMemberResponse]

    model_config = ConfigDict(from_attributes=True)


class ProjectSummary(BaseModel):
    project_id: int
    name: str
    description: str | None = None
    is_private: bool
    max_members: int
    owner_id: int
    invite_url: str | None = None
    member_count: int
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class SenderSummary(BaseModel):
    user_id: int
    email: str
    name: str
    nickname: str
    language: str
    profile_image: str | None = None
    model_config = ConfigDict(from_attributes=True)

class ProjectInvitesResponse(BaseModel):
    invite_id: int
    project: ProjectSummary

    model_config = ConfigDict(from_attributes=True)

class UserReceivedProjectInvitesResponse(BaseModel):
    invites: List[ProjectInvitesResponse]
    invite_count: int
    model_config = ConfigDict(from_attributes=True)

class DmInvitesResponse(BaseModel):
    invite_id: int
    sender: SenderSummary
    model_config = ConfigDict(from_attributes=True)


class UserReceivedDmInvitesResponse(BaseModel):
    invites: List[DmInvitesResponse]
    invite_count: int
    model_config = ConfigDict(from_attributes=True)



class MediaFileResponse(BaseModel):
    media_id: int | None = None
    project_id: int | None = None
    message_id: int | None = None
    uploader_id: int | None = None
    file_name: str | None = None
    file_url: str | None = None
    version: int | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    tag: str | None = None
    canvas_id: int | None = None

    model_config = ConfigDict(from_attributes=True)


class ProjectWithMediaFileResponse(BaseModel):
    project_id: int
    medias: List[MediaFileResponse]

    model_config = ConfigDict(from_attributes=True)


class UserWithMediaFileResponse(BaseModel):
    user_id: int
    medias: List[MediaFileResponse]

    model_config = ConfigDict(from_attributes=True)


class MediaFileWithCanvasRoomResponse(MediaFileResponse):
    canvas_id: int | None = None

    model_config = ConfigDict(from_attributes=True)


class MessageResponse(BaseModel):
    user: UserResponse | None = None
    media: MediaFileResponse | None = None
    message_id: int
    project_id: int
    sender_id: int
    content: str
    message_type: MessageType
    reply_to: int | None = None
    is_deleted: bool
    is_updated: bool
    created_at: datetime
    updated_at: datetime
    canvas_id: int | None = None
    is_schedule: bool | None = None

    model_config = ConfigDict(from_attributes=True)


class ProjectMessagesResponse(BaseModel):
    project_id: int
    messages: List[MessageResponse] | None = None

    model_config = ConfigDict(from_attributes=True)


class CanvasRoomResponse(BaseModel):
    """캔버스 방 응답 스키마"""
    canvas_id: int | None = None
    media_id: int | None = None
    project_id: int | None = None
    file_url: str | None = None
    creator_id: int | None = None
    created_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class LayerResponse(BaseModel):
    """레이어 응답 스키마"""
    canvas_layer_id: int
    canvas_id: int
    user_id: int
    layer_name: str
    is_visible: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class LayerObject(BaseModel):
    """레이어 객체 응답 스키마"""
    canvas_layer_object_id: int | None = None
    canvas_layer_id: int | None = None
    object_type: str | None = None
    x: Optional[float] = None
    y: Optional[float] = None
    points: Optional[List[Dict[str, float]]] = None
    fill: Optional[str] = None
    stroke: Optional[str] = None
    radius: Optional[float] = None
    width: Optional[float] = None
    height: Optional[float] = None
    z_index: int | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @field_validator("points", mode="before")
    @classmethod
    def parse_points(cls, v):
        if isinstance(v, str):
            return json.loads(v)
        return v

    model_config = ConfigDict(from_attributes=True)


class LayerCommentThread(BaseModel):
    thread_id: int
    layer_comment_id: int
    user_id: int
    profile_image: str | None = None
    nickname: str | None = None
    content: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class LayerComment(BaseModel):
    layer_comment_id: int
    canvas_layer_id: int
    x: float
    y: float
    creator_id: int
    created_at: datetime
    profile_image: str | None = None
    nickname: str | None = None

    threads: List[LayerCommentThread] | None = None

    model_config = ConfigDict(from_attributes=True)




class LayerWithObjectsANDCommentsResponse(LayerResponse):
    objects : List[LayerObject] | None = None
    comments: List[LayerComment] | None = None

    model_config = ConfigDict(from_attributes=True)


class CanvasRoomWithLayersResponse(BaseModel):
    canvas_id: int | None = None
    file_url: str | None = None
    layers: List[LayerWithObjectsANDCommentsResponse] | None = None

    model_config = ConfigDict(from_attributes=True)


class MediaWithCanvasResponse(BaseModel):
    media_id: int
    project_id: int
    message_id: int
    uploader_id: int
    canvas: CanvasRoomWithLayersResponse | None = None

    model_config = ConfigDict(from_attributes=True)

class MediaSummary(BaseModel):
    media_id: int
    project_id: int
    uploader_id: int
    file_name: str | None = None
    file_url: str | None = None
    tag: str | None = None

    model_config = ConfigDict(from_attributes=True)

class BookmarkWithMedia(BaseModel):
    bookmark_id: int
    media: MediaSummary
    model_config = ConfigDict(from_attributes=True)

class UserBookmarksResponse(BaseModel):
    user_id: int
    bookmarks: List[BookmarkWithMedia] | None = None
    model_config = ConfigDict(from_attributes=True)