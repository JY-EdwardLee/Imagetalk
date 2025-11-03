# app/models/memory.py
from datetime import datetime
import uuid, enum
from typing import Optional, List
from sqlalchemy import (
    String, Text, Integer, DateTime, UniqueConstraint,
    Index, Enum
    )
from sqlalchemy.sql import func, text
from sqlalchemy.orm import relationship, Mapped, mapped_column
from db.database import Base

# MediaFile 모델 정의
class MediaFile(Base):
    __tablename__ = "media_file"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    project_id : Mapped[int] = mapped_column(Integer, nullable=False)
    message_id : Mapped[int] = mapped_column(Integer, nullable=False)
    uploader_id : Mapped[int] = mapped_column(Integer, nullable=False)
    file_name : Mapped[String] = mapped_column(String(255), nullable=False)
    file_url : Mapped[String] = mapped_column(String(255), nullable=False)
    tag : Mapped[String] = mapped_column(String(255), nullable=True)
    version : Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at : Mapped[DateTime] = mapped_column(DateTime, nullable=False, default=func.now())
    updated_at : Mapped[DateTime] = mapped_column(DateTime, nullable=False, default=func.now(), onupdate=func.now())
    
    # project = relationship("Project", back_populates="media_files")
    # message = relationship("Message", back_populates="media_files")
    # uploader = relationship("User", back_populates="media_files")

# 사용 예시
# media_file = session.query(MediaFile).first()