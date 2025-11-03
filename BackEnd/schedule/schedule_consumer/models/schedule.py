# app/models/memory.py
from datetime import datetime
from sqlalchemy import (
    String, Text, Integer, DateTime, UniqueConstraint,
    Index, Enum
    )
from sqlalchemy.sql import func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import ForeignKey
from db.database import Base


# MediaFile 모델 정의
class Schedule(Base):
    __tablename__ = "schedule"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    project_id : Mapped[int] = mapped_column(Integer, nullable=True)
    user_id : Mapped[int] = mapped_column(Integer, nullable=False)
    name : Mapped[String] = mapped_column(String(255), nullable=False)
    color: Mapped[String] = mapped_column(String(255), nullable=False)
    description : Mapped[String] = mapped_column(String(255), nullable=True)
    start_date : Mapped[DateTime] = mapped_column(DateTime, nullable=False)
    end_date : Mapped[DateTime] = mapped_column(DateTime, nullable=False)
    created_at : Mapped[DateTime] = mapped_column(DateTime, nullable=False, default=func.now())
    updated_at : Mapped[DateTime] = mapped_column(DateTime, nullable=False, default=func.now(), onupdate=func.now())
    
    # 관계는 필요시 추가
    # project = relationship("Project", back_populates="schedules")
    # user = relationship("User", back_populates="schedules")

# 사용 예시:
# schedule = session.query(Schedule).first()
