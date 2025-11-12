from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload
from fastapi import Depends

from db.connection import get_db
from model.schedule import Schedule, ScheduleAttendee
from model.user import User


class ScheduleRepository:
    def __init__(self, session: Session = Depends(get_db)):
        self.session = session

    def get_schedule_by_schedule_id(self, schedule_id: int) -> Schedule:
        return self.session.scalar(select(Schedule).where(Schedule.schedule_id == schedule_id))

    def get_schedule_attendees_by_schedule_id(self, schedule_id: int) -> Schedule:
        stmt = (
            select(Schedule)
            .where(Schedule.schedule_id == schedule_id)
            .options(selectinload(Schedule.attendees),)
        )
        result = self.session.execute(stmt)
        return result.scalars().unique().first()