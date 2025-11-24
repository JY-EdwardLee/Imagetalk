import json
import time
from datetime import datetime

from fastapi import HTTPException, APIRouter, Depends, Header

from db.redis import client
from dependencies.headers import get_user_id_from_header
from model.friend import FriendStatus
from model.message import MessageType, Message
from model.user import User
from repository.bookmark import BookmarkRepository
from repository.media import MediaRepository
from repository.message import MessageRepository
from repository.project import ProjectRepository
from repository.schedule import ScheduleRepository
from repository.user import UserRepository
from schema.response import UserResponse, UserProjectsResponse, UserSchedulesResponse, \
    UserReceivedFriendRequestsResponse, UserRequestedFriendRequestsResponse, UserReceivedProjectInvitesResponse, \
    UserReceivedDmInvitesResponse, UserWithMediaFileResponse, UserFriendsResponse, UserBookmarksResponse, \
    UserNotificationsResponse



router = APIRouter(prefix="/users")


'''
    user_id에 해당하는 User 정보를 반환하는 API
    User가 존재할 경우 200
    User가 존재하지 않을 경우 404 반환
'''
@router.get("/{user_id}", status_code=200)
async def get_user_handler(
    user_id: int,
    user_repo: UserRepository = Depends(UserRepository),
) -> UserResponse:
    user: User | None = await user_repo.get_user_by_id(user_id=user_id)
    if user:
        return UserResponse.model_validate(user)
    raise HTTPException(status_code=404, detail="User Not Found")

@router.get("/{user_id}/friends", status_code=200)
async def get_user_friends_handler(
        user_id: int,
        user_repo: UserRepository = Depends(UserRepository),
) -> UserFriendsResponse:
    user: User | None = await user_repo.get_user_friends_by_user_id(user_id=user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User Not Found")

    return UserFriendsResponse.model_validate(
        {
            "user_id": user_id,
            "friends": user.friends,
            "friend_count": len(user.friends),
        })


@router.get("/{user_id}/projects", status_code=200)
async def get_user_projects_handler(
        user_id: int,
        user_repo: UserRepository = Depends(UserRepository),
        message_repo: MessageRepository = Depends(MessageRepository),
        is_private: bool | None = None,
) -> UserProjectsResponse:
    start = time.time()

    user: User = await user_repo.get_user_projects_by_user_id(user_id=user_id)

    if not user:
        raise HTTPException(status_code=404, detail="User Not Found")

    projects = user.projects

    if is_private is not None:
        projects = [p for p in projects if p.is_private == is_private]

    project_responses = []
    for p in projects:
        raw = client.get(f"last_message:{p.project_id}")
        has_image: bool | None = None
        content:str | None = None
        last_message_created_at = None
        if raw:
            last_message = json.loads(raw)
            has_image = last_message["message_type"] == "IMAGE"
            content = last_message["content"]
            last_message_created_at = datetime.fromisoformat(last_message["timestamp"])
        else:
            last_message = await message_repo.get_last_message_by_message_project_id(p.project_id)
            if last_message:
                has_image = last_message and last_message.message_type == MessageType.IMAGE
                content = last_message.content
                last_message_created_at = last_message.created_at

        project_name = p.name
        profile_images = [pm.user.profile_image for pm in p.project_members if pm.user and pm.user.profile_image]
        if p.is_private:
            project_name = next((pm.user.nickname for pm in p.project_members if pm.user.nickname != user.nickname), user.nickname)
            profile_images = [pm.user.profile_image for pm in p.project_members if pm.user.profile_image != user.profile_image]


        # unread_count - user:{user_id}:project:{project_id}:unread_count , redis 키 형식

        unread_count = client.get(f"user:{user_id}:project:{p.project_id}:unread_count")
        unread_count = int(unread_count) if unread_count else None

        project_responses.append({
            "project_id": p.project_id,
            "project_name": project_name,
            "project_description": p.description,
            "is_private": p.is_private,
            "max_members": p.max_members,
            "owner_id": p.owner_id,
            "member_count": len(p.project_members),
            "last_message": content,
            "last_message_created_at": last_message_created_at,
            "has_image": True if has_image else False,
            "unread_count": unread_count,
            "joined_at": next(
                (pm.joined_at for pm in p.project_members if pm.user_id == user_id),
                None,
            ),
            "profile_images": profile_images
        })

    end = time.time()
    print(f"실행 시간: {end - start:.4f}초")

    return UserProjectsResponse.model_validate({
        "user_id": user.user_id,
        "total_count": len(projects),
        "projects": project_responses,
    })


@router.get("/{user_id}/schedules", status_code=200)
async def get_user_schedules_handler(
        user_id: int,
        user_repo: UserRepository = Depends(UserRepository),
        schedule_repo: ScheduleRepository = Depends(ScheduleRepository),
) -> UserSchedulesResponse:
    user: User | None = await user_repo.get_user_schedules_by_user_id(user_id=user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User Not Found")

    schedules = await schedule_repo.get_schedules_by_user_id(user_id=user_id)

    return UserSchedulesResponse.model_validate({
        "user_id": user_id,
        "schedules": schedules,
    })


@router.get("/{user_id}/friend-requests/received", status_code=200)
async def get_user_received_friends_requests_handler(
    user_id: int,
    user_repo: UserRepository = Depends(UserRepository),
) -> UserReceivedFriendRequestsResponse:
    user: User | None = await user_repo.get_user_received_friends_requests_by_user_id(user_id=user_id)

    if not user:
        raise HTTPException(status_code=404, detail="User Not Found")

    pending_requests = [
        f for f in user.friend_requests_received
        if f.status == FriendStatus.PENDING
    ]

    return UserReceivedFriendRequestsResponse.model_validate({
            "user_id": user.user_id,
            "received_requests": pending_requests,
    })

@router.get("/{user_id}/friend-requests/requested", status_code=200)
async def get_user_requested_friend_requests_handler(
        user_id: int,
        user_repo: UserRepository = Depends(UserRepository),
) -> UserRequestedFriendRequestsResponse:
    user: User | None = await user_repo.get_user_requested_friends_requests_by_user_id(user_id=user_id)

    if not user:
        raise HTTPException(status_code=404, detail="User Not Found")

    pending_requests = [
        f for f in user.friend_requests_sent
        if f.status == FriendStatus.PENDING
    ]

    return UserRequestedFriendRequestsResponse.model_validate({
        "user_id": user.user_id,
        "requested_requests": pending_requests,
    })


@router.get("/{user_id}/project_invites/received", status_code=200)
async def get_user_project_invites_received_handler(
        user_id: int,
        project_repo: ProjectRepository = Depends(ProjectRepository),
) -> UserReceivedProjectInvitesResponse:
    invites = await project_repo.get_project_invites_by_user_id(user_id=user_id)
    if invites:
        return UserReceivedProjectInvitesResponse.model_validate(
            {"invites": invites, "invite_count": len(invites)}
        )
    raise HTTPException(status_code=404, detail="Project Invites Not Found")

@router.get("/{user_id}/dm_invites/received", status_code=200)
async def get_user_dm_invites_received_handler(
        user_id: int,
        project_repo: ProjectRepository = Depends(ProjectRepository),
) -> UserReceivedDmInvitesResponse:
    invites = await project_repo.get_dm_invites_by_user_id(user_id=user_id)
    return UserReceivedDmInvitesResponse.model_validate(
            {"invites": invites, "invite_count": len(invites)}
    )

@router.get("/{user_id}/medias", status_code=200)
async def get_user_medias_handler(
        user_id: int,
        user_repo: UserRepository = Depends(UserRepository),
) -> UserWithMediaFileResponse:
    user = await user_repo.get_user_medias_by_user_id(user_id=user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User Not Found")

    return UserWithMediaFileResponse.model_validate({
        "user_id": user_id,
        "medias": [media for project in user.projects for media in project.medias],
    })


@router.get("/{user_id}/bookmarks", status_code=200)
async def get_user_bookmarks_handler(
        user_id: int,
        bookmark_repo: BookmarkRepository = Depends(BookmarkRepository),
        user_repo: UserRepository = Depends(UserRepository),
) -> UserBookmarksResponse:
    user = await user_repo.get_user_by_id(user_id=user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User Not Found")

    bookmarks = await bookmark_repo.get_bookmarks_by_user_id(user_id=user_id)
    return UserBookmarksResponse.model_validate({
        "user_id": user_id,
        "bookmarks": bookmarks,
    })

@router.get("/{user_id}/notifications", status_code=200)
async def get_user_notifications_handler(
        user_id: int,
        user_repo: UserRepository = Depends(UserRepository),
) -> UserNotificationsResponse:
    user = await user_repo.get_user_notifications_by_user_id(user_id=user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User Not Found")

    return UserNotificationsResponse.model_validate({
        "user_id": user_id,
        "notifications": user.notifications,
    })

