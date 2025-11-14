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
    user_id: int | None = None
    email: str | None = None
    name: str | None = None
    nickname: str | None = None
    language: str | None = None
    profile_image: str | None = None
    social_provider: str | None = None

    model_config = ConfigDict(from_attributes=True)

class UserFriend(BaseModel):
    friend_id: int | None = None
    status: FriendStatus | None = None
    created_at: datetime | None = None
    friend: UserResponse | None = None

    model_config = ConfigDict(from_attributes=True)


class UserFriendsResponse(BaseModel):
    user_id: int | None = None
    friend_count: int | None = None
    friends: List[UserFriend] | None = None

    model_config = ConfigDict(from_attributes=True)


class Notification(BaseModel):
    notification_id: int | None = None
    user_id: int | None = None
    type: NotificationType | None = None
    title: str | None = None
    content: str | None = None
    related_id: int | None = None
    is_read: bool | None = None
    created_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)

class UserNotificationsResponse(BaseModel):
    user_id: int | None = None
    notifications: List[Notification] | None = None

    model_config = ConfigDict(from_attributes=True)

class ProjectMembershipInfo(BaseModel):
    role: MemberRole | None = None
    joined_at: datetime | None = None

class ProjectResponse(BaseModel):
    project_id: int | None = None
    name: str | None = None
    description: str | None = None
    is_private: bool | None = None
    max_members: int | None = None
    owner_id: int | None = None
    invite_url: str | None = None
    created_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class ProjectSummaryResponse(BaseModel):
    project_id: int | None = None
    project_name: str | None = None
    project_description: str | None = None
    is_private: bool | None = None
    max_members: int | None = None
    owner_id: int | None = None
    member_count: int | None = None
    last_message : str | None = None
    last_message_created_at: datetime | None = None
    has_image : bool | None = None
    unread_count : int | None = None
    joined_at: datetime | None = None
    profile_images: List[str] | None = None

    model_config = ConfigDict(from_attributes=True)


class UserProjectsResponse(BaseModel):
    user_id: int | None = None
    projects: List[ProjectSummaryResponse] | None = None
    total_count: int | None = None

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
    project_id: int | None = None
    schedules: List[ScheduleResponse] | None = None

    model_config = ConfigDict(from_attributes=True)


class ScheduleAttendeeResponse(BaseModel):
    schedule_id: int | None = None
    user_id: int | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class ScheduleWithAttendeesResponse(ScheduleResponse):
    attendees: List[UserResponse] | None = None

    model_config = ConfigDict(from_attributes=True)




class UserSchedulesResponse(BaseModel):
    user_id: int | None = None
    schedules: List[ScheduleResponse] | None = None

    model_config = ConfigDict(from_attributes=True)


# 사용할 일이 있을지는 모르겠으나 일단 만들어 둠.
class FriendResponse(BaseModel):
    friend_id: int | None = None
    requester_id: int | None = None
    receiver_id: int | None = None
    status: FriendStatus | None = None
    created_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class FriendWithUserInfoResponse(BaseModel):
    user_id: int | None = None
    email: str | None = None
    name: str | None = None
    nickname: str | None = None
    language: str | None = None
    profile_image: str | None = None
    social_provider: str | None = None
    model_config = ConfigDict(from_attributes=True)


class ReceivedFriendRequestResponse(BaseModel):
    requester: FriendWithUserInfoResponse | None = None
    friend_id: int | None = None
    status: FriendStatus | None = None
    created_at: datetime | None = None
    model_config = ConfigDict(from_attributes=True)


class UserReceivedFriendRequestsResponse(BaseModel):
    user_id: int | None = None
    received_requests: List[ReceivedFriendRequestResponse] | None = None
    model_config = ConfigDict(from_attributes=True)


class RequestedFriendRequestResponse(BaseModel):
    receiver: FriendWithUserInfoResponse | None = None
    friend_id: int | None = None
    status: FriendStatus | None = None
    created_at: datetime | None = None
    model_config = ConfigDict(from_attributes=True)


class UserRequestedFriendRequestsResponse(BaseModel):
    user_id: int | None = None
    requested_requests: List[RequestedFriendRequestResponse] | None = None
    model_config = ConfigDict(from_attributes=True)


class ProjectMemberResponse(BaseModel):
    user: UserResponse | None = None
    role: MemberRole | None = None
    joined_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class ProjectWithMembersResponse(BaseModel):
    project_id : int | None = None
    member_count: int | None = None
    project_members: List[ProjectMemberResponse] | None = None

    model_config = ConfigDict(from_attributes=True)


class ProjectSummary(BaseModel):
    project_id: int | None = None
    name: str | None = None
    description: str | None = None
    is_private: bool | None = None
    max_members: int | None = None
    owner_id: int | None = None
    invite_url: str | None = None
    member_count: int | None = None
    created_at: datetime | None = None
    model_config = ConfigDict(from_attributes=True)

class SenderSummary(BaseModel):
    user_id: int | None = None
    email: str | None = None
    name: str | None = None
    nickname: str | None = None
    language: str | None = None
    profile_image: str | None = None
    model_config = ConfigDict(from_attributes=True)

class ProjectInvitesResponse(BaseModel):
    invite_id: int | None = None
    project: ProjectSummary | None = None

    model_config = ConfigDict(from_attributes=True)

class UserReceivedProjectInvitesResponse(BaseModel):
    invites: List[ProjectInvitesResponse] | None = None
    invite_count: int | None = None
    model_config = ConfigDict(from_attributes=True)

class DmInvitesResponse(BaseModel):
    invite_id: int | None = None
    sender: SenderSummary | None = None
    model_config = ConfigDict(from_attributes=True)


class UserReceivedDmInvitesResponse(BaseModel):
    invites: List[DmInvitesResponse] | None = None
    invite_count: int | None = None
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
    project_id: int | None = None
    medias: List[MediaFileResponse] | None = None

    model_config = ConfigDict(from_attributes=True)


class UserWithMediaFileResponse(BaseModel):
    user_id: int | None = None
    medias: List[MediaFileResponse] | None = None

    model_config = ConfigDict(from_attributes=True)


class MediaFileWithCanvasRoomResponse(MediaFileResponse):
    canvas_id: int | None = None

    model_config = ConfigDict(from_attributes=True)


class MessageResponse(BaseModel):
    user: UserResponse | None = None
    media: MediaFileResponse | None = None
    message_id: int | None = None
    project_id: int | None = None
    sender_id: int | None = None
    content: str | None = None
    message_type: MessageType | None = None
    reply_to: int | None = None
    is_deleted: bool | None = None
    is_updated: bool | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    canvas_id: int | None = None
    is_schedule: bool | None = None

    model_config = ConfigDict(from_attributes=True)


class ProjectMessagesResponse(BaseModel):
    project_id: int | None = None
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
    canvas_layer_id: int | None = None
    canvas_id: int | None = None
    user_id: int | None = None
    layer_name: str | None = None
    is_visible: bool | None = None
    created_at: datetime | None = None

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
    thread_id: int | None = None
    layer_comment_id: int | None = None
    user_id: int | None = None
    profile_image: str | None = None
    nickname: str | None = None
    content: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class LayerComment(BaseModel):
    layer_comment_id: int | None = None
    canvas_layer_id: int | None = None
    x: float | None = None
    y: float | None = None
    creator_id: int | None = None
    created_at: datetime | None = None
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
    media_id: int | None = None
    project_id: int | None = None
    message_id: int | None = None
    uploader_id: int | None = None
    canvas: CanvasRoomWithLayersResponse | None = None

    model_config = ConfigDict(from_attributes=True)

class MediaSummary(BaseModel):
    media_id: int | None = None
    project_id: int | None = None
    uploader_id: int | None = None
    file_name: str | None = None
    file_url: str | None = None
    tag: str | None = None

    model_config = ConfigDict(from_attributes=True)

class BookmarkWithMedia(BaseModel):
    bookmark_id: int | None = None
    media: MediaSummary | None = None
    model_config = ConfigDict(from_attributes=True)

class UserBookmarksResponse(BaseModel):
    user_id: int | None = None
    bookmarks: List[BookmarkWithMedia] | None = None
    model_config = ConfigDict(from_attributes=True)