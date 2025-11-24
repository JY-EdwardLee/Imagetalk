from typing import List, Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session, selectinload
from fastapi import Depends

from db.connection import get_db
from model.project import Project, ProjectInvite, InviteStatus, ProjectMember
from model.user import User
from schema.response import ProjectSchedulesResponse


class ProjectRepository:
    def __init__(self, session: AsyncSession = Depends(get_db)):
        self.session = session

    async def get_project_by_project_id(self, project_id: int) -> Project:
        return await self.session.scalar(select(Project).where(Project.project_id == project_id))

    async def get_project_schedules_by_project_id(self, project_id: int) -> Project:
        stmt = (
            select(Project)
            .where(Project.project_id == project_id)
            .options(selectinload(Project.schedules))
        )
        result = await self.session.execute(stmt)
        return result.scalars().unique().first()


    async def get_project_members_by_project_id(self, project_id: int) -> Project:
        stmt = (
            select(Project)
            .outerjoin(Project.project_members)
            .outerjoin(ProjectMember.user)
            .where(Project.project_id == project_id)
            .where(
                (User.user_id.isnot(None)) & (User.is_deleted.is_(False))
            )
            .options(
                selectinload(Project.project_members)
                .selectinload(ProjectMember.user)
            )
        )
        result = await self.session.execute(stmt)
        return result.scalars().unique().first()


    async def get_project_invites_by_user_id(self, user_id: int) -> List[ProjectInvite]:
        stmt = (
            select(ProjectInvite)
            .options(selectinload(ProjectInvite.sender),
                     selectinload(ProjectInvite.project))
            .join(Project, ProjectInvite.project_id == Project.project_id)
            .where(
                ProjectInvite.receiver_id == user_id,
                ProjectInvite.status == InviteStatus.PENDING,
                Project.is_private.is_(False)
            )
        )
        result = await self.session.execute(stmt)
        result = list(result.scalars().all())
        return result


    async def get_dm_invites_by_user_id(self, user_id: int) -> List[ProjectInvite]:
        stmt = (
            select(ProjectInvite)
            .options(selectinload(ProjectInvite.sender))
            .join(Project, ProjectInvite.project_id == Project.project_id)
            .where(
                ProjectInvite.receiver_id == user_id,
                ProjectInvite.status == InviteStatus.PENDING,
                Project.is_private.is_(True)
            )
        )
        result = await self.session.execute(stmt)
        result = list(result.scalars().all())
        return result


    async def get_projects_by_user_id(self, user_id: int) -> List[Project]:
        stmt = (
            select(Project)
            .join(ProjectMember)
            .where(
                ProjectMember.user_id == user_id,
            )
        )
        result = await self.session.execute(stmt)
        result = list(result.scalars().all())
        return result