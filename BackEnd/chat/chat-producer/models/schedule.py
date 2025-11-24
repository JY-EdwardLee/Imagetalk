"""
스케줄 관련 SQLAlchemy 모델
"""

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.sql import func
from db.database import Base


class Schedule(Base):
    """스케줄 모델"""
    __tablename__ = "schedule"
    
    schedule_id = Column(Integer, primary_key=True, index=True, name="id")
    project_id = Column(Integer, nullable=True)
    user_id = Column(Integer, nullable=False)
    name = Column(String(255), nullable=False)
    color = Column(String(255), nullable=False)
    description = Column(String(255), nullable=True)
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

