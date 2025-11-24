from typing import List

from sqlalchemy import (
    String, Text, Integer, DateTime, UniqueConstraint,
    Index, Enum, ForeignKey
    )
from sqlalchemy.sql import func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base


class Schedule(Base):
    __tablename__ = "schedule"
    schedule_id: Mapped[int] = mapped_column("id", Integer, primary_key=True, index=True)
    project_id : Mapped[int] = mapped_column(Integer, ForeignKey('projects.project_id'), nullable=True)
    user_id : Mapped[int] = mapped_column(Integer, ForeignKey('users.user_id'), default=1, nullable=False)
    name : Mapped[String] = mapped_column(String(255), nullable=False)
    color: Mapped[String] = mapped_column(String(255), nullable=False)
    description : Mapped[String] = mapped_column(String(255), nullable=True)
    start_date : Mapped[DateTime] = mapped_column(DateTime, nullable=False)
    end_date : Mapped[DateTime] = mapped_column(DateTime, nullable=False)
    created_at : Mapped[DateTime] = mapped_column(DateTime, nullable=False, default=func.now())
    updated_at : Mapped[DateTime] = mapped_column(DateTime, nullable=False, default=func.now(), onupdate=func.now())


    attendee = relationship("ScheduleAttendee", back_populates="schedule", cascade="all, delete-orphan") # 참석자 관계를 정의
    # 관계는 필요시 추가
    project = relationship("Project", back_populates="schedules")
    user = relationship("User", back_populates="schedules")

    attendees = relationship(
        "User",
        secondary="schedule_attendee",
        viewonly=True,
        primaryjoin="Schedule.schedule_id == ScheduleAttendee.schedule_id",
        secondaryjoin="User.user_id == ScheduleAttendee.user_id",
        back_populates="schedules_attending",  # User 쪽에 정의 필요
        foreign_keys="[ScheduleAttendee.schedule_id, ScheduleAttendee.user_id]",
        lazy="select",
    )


# 사용 예시:
# schedule = session.query(Schedule).first()

class ScheduleAttendee(Base):
    __tablename__ = "schedule_attendee"
    schedule_id : Mapped[int] = mapped_column(Integer, ForeignKey("schedule.id", ondelete="CASCADE"), primary_key=True)
    user_id : Mapped[int] = mapped_column(Integer, ForeignKey('users.user_id') ,primary_key=True)
    created_at : Mapped[DateTime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at : Mapped[DateTime] = mapped_column(DateTime, nullable=False, default=func.now(), onupdate=func.now())

    schedule = relationship("Schedule", back_populates="attendee") # 참석자 관계를 정의
    user = relationship("User", back_populates="attendee")