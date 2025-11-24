from typing import List

from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session, selectinload
from fastapi import Depends

from db.connection import get_db
from model.schedule import Schedule, ScheduleAttendee
from model.user import User


class ScheduleRepository:
    def __init__(self, session: AsyncSession = Depends(get_db)):
        self.session = session

    async def get_schedule_by_schedule_id(self, schedule_id: int) -> Schedule:
        return await self.session.scalar(select(Schedule).where(Schedule.schedule_id == schedule_id))

    async def get_schedule_attendees_by_schedule_id(self, schedule_id: int) -> Schedule:
        stmt = (
            select(Schedule)
            .where(Schedule.schedule_id == schedule_id)
            .options(selectinload(Schedule.attendees),)
        )
        result = await self.session.execute(stmt)
        return result.scalars().unique().first()

    async def get_schedules_by_user_id(self, user_id: int) -> List[Schedule]:
        stmt = (
            select(Schedule)
            .distinct()
            .join(ScheduleAttendee, Schedule.schedule_id == ScheduleAttendee.schedule_id, isouter=True)
            .where(
                or_(
                    ScheduleAttendee.user_id == user_id,
                    Schedule.user_id == user_id
                )
            )
        )

        result = await self.session.execute(stmt)
        return list(result.scalars().all())