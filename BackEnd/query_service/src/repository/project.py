from typing import List, Any

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload
from fastapi import Depends

from db.connection import get_db
from model.project import Project, ProjectInvite, InviteStatus, ProjectMember


class ProjectRepository:
    def __init__(self, session: Session = Depends(get_db)):
        self.session = session

    def get_project_by_project_id(self, project_id: int) -> Project:
        return self.session.scalar(select(Project).where(Project.project_id == project_id))


    def get_project_members_by_project_id(self, project_id: int) -> Project:
        stmt = (
            select(Project)
            .where(Project.project_id == project_id)
            .options(selectinload(Project.project_members)
                     .selectinload(ProjectMember.user))
        )
        result = self.session.execute(stmt)
        return result.scalars().unique().first()


    def get_project_invites_by_user_id(self, user_id: int) -> list[ProjectInvite]:
        stmt = (
            select(ProjectInvite)
            .join(Project, ProjectInvite.project_id == Project.project_id)
            .where(
                ProjectInvite.receiver_id == user_id,
                ProjectInvite.status == InviteStatus.PENDING,
                Project.is_private.is_(False)
            )
        )
        return list(self.session.scalars(stmt).all())


    def get_dm_invites_by_user_id(self, user_id: int) -> list[ProjectInvite]:
        stmt = (
            select(ProjectInvite)
            .join(Project, ProjectInvite.project_id == Project.project_id)
            .where(
                ProjectInvite.receiver_id == user_id,
                ProjectInvite.status == InviteStatus.PENDING,
                Project.is_private.is_(True)
            )
        )
        return list(self.session.scalars(stmt).all())


    def get_projects_by_user_id(self, user_id: int) -> List[Project]:
        stmt = (
            select(Project)
            .join(ProjectMember)
            .where(
                ProjectMember.user_id == user_id,
            )
        )
        return list(self.session.scalars(stmt).all())