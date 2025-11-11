from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload
from fastapi import Depends

from model.schedule import Schedule, ScheduleAttendee
from db.connection import get_db
from model.project import Project, ProjectMember
from model.user import User


class UserRepository:
    def __init__(self, session: Session = Depends(get_db)):
        self.session = session

    def get_user_by_id(self, user_id: int) -> User:
        return self.session.scalar(select(User).where(User.user_id == user_id))

    def get_user_medias_by_user_id(self, user_id: int) -> User:
        stmt = (
            select(User)
            .where(User.user_id == user_id)
            .options(selectinload(User.medias))
        )
        result = self.session.execute(stmt)
        return result.scalars().unique().first()

    def get_user_schedules_by_user_id(self, user_id: int) -> User:
        stmt = (
            select(User)
            .where(User.user_id == user_id)
            .options(selectinload(User.schedules))
        )
        result = self.session.execute(stmt)
        return result.scalars().unique().first()

    def get_user_projects_by_user_id(self, user_id: int) -> User:
        stmt = (
            select(User)
            .where(User.user_id == user_id)
            .options(
                selectinload(User.projects)
                .selectinload(Project.project_members)
                .selectinload(ProjectMember.user),
            )
        )
        result = self.session.execute(stmt)
        return result.scalars().unique().first()
