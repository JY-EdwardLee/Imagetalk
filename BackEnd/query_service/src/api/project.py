from fastapi import HTTPException, APIRouter, Depends

from model.project import Project
from repository.project import ProjectRepository
from schema.response import ProjectResponse, ProjectWithMembersResponse, ProjectMessagesResponse, \
    ProjectSchedulesResponse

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
    project: Project = project_repo.get_project_by_project_id(project_id)
    if project:
        return ProjectWithMembersResponse.model_validate(project)
    raise HTTPException(status_code=404, detail="Project Not Found")


@router.get("/{project_id}/messages")
def get_project_messages_handler(
        project_id: int,
        project_repo: ProjectRepository = Depends(ProjectRepository),
) -> ProjectMessagesResponse:
    project: Project = project_repo.get_project_by_project_id(project_id)
    if project:
        return ProjectMessagesResponse.model_validate(project)
    raise HTTPException(status_code=404, detail="Project Not Found")


@router.get("/{project_id}/schedules")
def get_project_with_schedule_handler(
        project_id: int,
        project_repo: ProjectRepository = Depends(ProjectRepository),
) -> ProjectSchedulesResponse:
    project: Project = project_repo.get_project_by_project_id(project_id)
    if project:
        return ProjectSchedulesResponse.model_validate(project)
    raise HTTPException(status_code=404, detail="Project Not Found")

