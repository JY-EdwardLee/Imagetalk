from sqlalchemy import (
    String, Text, Integer, DateTime, UniqueConstraint,
    Index, Enum, ForeignKey
    )
from sqlalchemy.sql import func
from sqlalchemy.orm import Mapped, mapped_column
from .base import Base


class Schedule(Base):
    __tablename__ = "schedule"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    project_id : Mapped[int] = mapped_column(Integer, ForeignKey('projects.project_id') ,nullable=False)
    user_id : Mapped[int] = mapped_column(Integer, ForeignKey('users.user_id'), nullable=False)
    name : Mapped[String] = mapped_column(String(255), nullable=False)
    color: Mapped[String] = mapped_column(String(255), nullable=False)
    description : Mapped[String] = mapped_column(String(255), nullable=True)
    start_date : Mapped[DateTime] = mapped_column(DateTime, nullable=False)
    end_date : Mapped[DateTime] = mapped_column(DateTime, nullable=False)
    created_at : Mapped[DateTime] = mapped_column(DateTime, nullable=False, default=func.now())
    updated_at : Mapped[DateTime] = mapped_column(DateTime, nullable=False, default=func.now(), onupdate=func.now())