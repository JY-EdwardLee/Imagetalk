from sqlalchemy import (
    String, Text, Integer, DateTime, UniqueConstraint,
    Index, Enum, ForeignKey
    )
from sqlalchemy.sql import func, text
from sqlalchemy.orm import relationship, Mapped, mapped_column
from .base import Base
from .canvas import CanvasRoom # relationship을 위한 CanvasRoom 미리 로딩

# MediaFile 모델 정의
class MediaFile(Base):
    __tablename__ = "media_file"
    media_id: Mapped[int] = mapped_column("id", Integer, primary_key=True, index=True)
    project_id : Mapped[int] = mapped_column(Integer, ForeignKey('projects.project_id'), nullable=False)
    message_id : Mapped[int] = mapped_column(Integer, ForeignKey('messages.message_id'), nullable=False)
    uploader_id : Mapped[int] = mapped_column(Integer, ForeignKey('users.user_id'), nullable=False)
    file_name : Mapped[String] = mapped_column(String(255), nullable=False)
    file_url : Mapped[String] = mapped_column(String(255), nullable=False)
    tag : Mapped[String] = mapped_column(String(255), nullable=True)
    version : Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at : Mapped[DateTime] = mapped_column(DateTime, nullable=False, default=func.now())
    updated_at : Mapped[DateTime] = mapped_column(DateTime, nullable=False, default=func.now(), onupdate=func.now())

    canvas = relationship("CanvasRoom", back_populates="media", lazy="select", uselist=False)
    uploader = relationship("User", back_populates="medias", lazy="select")
    project = relationship("Project", back_populates="medias", lazy="select")

    @property
    def canvas_id(self) -> int | None:
        return self.canvas.canvas_id if self.canvas else None