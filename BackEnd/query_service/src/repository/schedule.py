from sqlalchemy import select
from sqlalchemy.orm import Session
from fastapi import Depends

from db.connection import get_db
from model.schedule import Schedule

class ScheduleRepository:
    def __init__(self, session: Session = Depends(get_db)):
        self.session = session

    def get_schedule_by_schedule_id(self, schedule_id: int) -> Schedule:
        return self.session.scalar(select(Schedule).where(Schedule.schedule_id == schedule_id))
