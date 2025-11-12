from typing import List

from fastapi import HTTPException, APIRouter, Depends

from model.media import MediaFile
from model.message import Message
from model.project import Project
from repository.media import MediaRepository
from repository.message import MessageRepository
from repository.project import ProjectRepository
from schema.response import ProjectResponse, ProjectWithMembersResponse, ProjectMessagesResponse, \
    ProjectSchedulesResponse, ProjectWithMediaFileResponse, MediaFileResponse

from datetime import datetime

router = APIRouter(prefix="/projects")


@router.get("/{project_id}")
def get_project_handler(
        project_id: int,
        project_repo: ProjectRepository = Depends(ProjectRepository),
) -> ProjectResponse:
    project: Project = project_repo.get_project_by_project_id(project_id)
    if project:
        return ProjectResponse.model_validate(project)
    raise HTTPException(status_code=404, detail="Project Not Found")

@router.get("/{project_id}/members")
def get_project_members_handler(
        project_id: int,
        project_repo: ProjectRepository = Depends(ProjectRepository),
) -> ProjectWithMembersResponse:
    project: Project = project_repo.get_project_members_by_project_id(project_id)
    if project:
        return ProjectWithMembersResponse.model_validate(project)
    raise HTTPException(status_code=404, detail="Project Not Found")


@router.get("/{project_id}/messages")
def get_project_messages_handler(
        project_id: int,
        cursor_created_at: datetime | None = None,
        cursor_message_id: int | None = None,
        limit: int | None = 20,
        project_repo: ProjectRepository = Depends(ProjectRepository),
        message_repo: MessageRepository = Depends(MessageRepository),
) -> ProjectMessagesResponse:
    project: Project = project_repo.get_project_by_project_id(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project Not Found")

    if cursor_created_at and cursor_message_id:
        message: List[Message] = message_repo.get_messages_by_project_id_and_cursor(
            project_id=project_id, cursor_created_at=cursor_created_at, cursor_message_id=cursor_message_id, limit=limit)
        return ProjectMessagesResponse.model_validate({
            "project_id": project_id,
            "messages": message,
        }
        )

    message: List[Message] = message_repo.get_messages_by_project_id_init(project_id=project_id, limit=limit)
    return ProjectMessagesResponse.model_validate({
        "project_id": project_id,
        "messages": message,
    })

@router.get("/{project_id}/schedules")
def get_project_with_schedules_handler(
        project_id: int,
        project_repo: ProjectRepository = Depends(ProjectRepository),
) -> ProjectSchedulesResponse:
    project: Project = project_repo.get_project_by_project_id(project_id)
    if project:
        return ProjectSchedulesResponse.model_validate(project)
    raise HTTPException(status_code=404, detail="Project Not Found")


@router.get("/{project_id}/medias")
def get_project_medias_handler(
        project_id: int,
        media_repo: MediaRepository = Depends(MediaRepository),
        project_repo: ProjectRepository = Depends(ProjectRepository),
) -> ProjectWithMediaFileResponse:
    project: Project = project_repo.get_project_by_project_id(project_id)

    if not project:
        raise HTTPException(status_code=404, detail="Project Not Found")


    medias: List[MediaFile] = media_repo.get_medias_by_project_id(project_id)
    return ProjectWithMediaFileResponse.model_validate({
        "project_id": project_id,
        "medias": medias,
    })

