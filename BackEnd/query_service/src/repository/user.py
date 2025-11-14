from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session, selectinload
from fastapi import Depends

from model.friend import Friend
from model.media import MediaFile
from model.schedule import Schedule, ScheduleAttendee
from db.connection import get_db
from model.project import Project, ProjectMember
from model.user import User


class UserRepository:
    def __init__(self, session: AsyncSession = Depends(get_db)):
        self.session = session

    async def get_user_by_id(self, user_id: int) -> User:
        return await self.session.scalar(select(User).where(User.user_id == user_id, User.is_deleted == False))

    async def get_user_received_friends_requests_by_user_id(self, user_id: int) -> User:
        stmt = (
            select(User)
            .where(User.user_id == user_id, User.is_deleted == False)
            .options(selectinload(User.friend_requests_received).selectinload(Friend.requester))
        )
        result = await self.session.execute(stmt)
        return result.scalars().unique().first()

    async def get_user_requested_friends_requests_by_user_id(self, user_id: int) -> User:
        stmt = (
            select(User)
            .where(User.user_id == user_id, User.is_deleted == False)
            .options(selectinload(User.friend_requests_sent).selectinload(Friend.receiver))
        )
        result = await self.session.execute(stmt)
        return result.scalars().unique().first()

    async def get_user_friends_by_user_id(self, user_id: int) -> User:
        stmt = (
            select(User)
            .where(User.user_id == user_id, User.is_deleted == False)
            .options(
                selectinload(User.friend_requests_sent).selectinload(Friend.receiver),
                selectinload(User.friend_requests_received).selectinload(Friend.requester)
            )
        )
        result = await self.session.execute(stmt)
        return result.scalars().unique().first()

    async def get_user_medias_by_user_id(self, user_id: int) -> User:
        stmt = (
            select(User)
            .where(User.user_id == user_id, User.is_deleted == False)
            .options(selectinload(User.projects).selectinload(Project.medias).selectinload(MediaFile.canvas))
        )
        result = await self.session.execute(stmt)
        return result.scalars().unique().first()

    async def get_user_schedules_by_user_id(self, user_id: int) -> User:
        stmt = (
            select(User)
            .where(User.user_id == user_id, User.is_deleted == False)
            .options(selectinload(User.schedules))
        )
        result = await self.session.execute(stmt)
        return result.scalars().unique().first()

    async def get_user_projects_by_user_id(self, user_id: int) -> User:
        stmt = (
            select(User)
            .where(User.user_id == user_id, User.is_deleted == False)
            .options(
                selectinload(User.projects)
                .selectinload(Project.project_members)
                .selectinload(ProjectMember.user),
            )
        )
        result = await self.session.execute(stmt)
        return result.scalars().unique().first()


    async def get_user_notifications_by_user_id(self, user_id: int) -> User:
        stmt = (
            select(User)
            .where(User.user_id == user_id, User.is_deleted == False)
            .options(
                selectinload(User.notifications)
            )
        )
        result = await self.session.execute(stmt)
        return result.scalars().unique().first()