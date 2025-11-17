from sqlalchemy import Column, BigInteger, Integer, String, Boolean, DateTime, Text, ForeignKey, JSON, Float
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .base import Base

import enum

class CanvasRoom(Base):
    """캔버스 방 모델"""
    __tablename__ = "canvas_rooms"

    canvas_id = Column(BigInteger, primary_key=True, autoincrement=True)
    media_id = Column(BigInteger, ForeignKey('media_file.id'), nullable=False, index=True)
    file_url = Column(String(255), nullable=True)  # 이미지 URL (MediaFile 조인 없이 바로 접근 가능)
    creator_id = Column(BigInteger, nullable=False)  # DB의 실제 컬럼명
    project_id = Column(BigInteger, nullable=False, index=True)
    created_at = Column(DateTime, server_default=func.now())

    media = relationship("MediaFile", back_populates="canvas", lazy="select", uselist=False)
    # 관계 설정
    layers = relationship("CanvasLayer", back_populates="canvas_room", lazy="selectin")


class CanvasLayer(Base):
    """캔버스 레이어 모델 (유저별)"""
    __tablename__ = "canvas_layers"

    canvas_layer_id = Column(BigInteger, primary_key=True, autoincrement=True)
    canvas_id = Column(BigInteger, ForeignKey("canvas_rooms.canvas_id"), nullable=False, index=True)
    user_id = Column(BigInteger, nullable=False, index=True)
    layer_name = Column(String(100), nullable=False)
    is_visible = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())

    # 관계 설정
    canvas_room = relationship("CanvasRoom", back_populates="layers", lazy="selectin")
    objects = relationship("CanvasLayerObject", back_populates="layer", lazy="selectin")
    comments = relationship("CanvasLayerComment", back_populates="layer", lazy="selectin")


class ObjectType(str, enum.Enum):
    LINE = 'LINE'
    RECTANGLE = 'RECTANGLE'
    CIRCLE = 'CIRCLE'
    PEN = 'PEN'


class CanvasLayerObject(Base):
    """캔버스 레이어 객체 모델"""
    __tablename__ = "canvas_layer_objects"

    canvas_layer_object_id = Column(BigInteger, primary_key=True, autoincrement=False)  # Redis에서 생성한 ID 사용
    canvas_layer_id = Column(BigInteger, ForeignKey("canvas_layers.canvas_layer_id"), nullable=False, index=True)
    object_type = Column(String(20), nullable=False)  # LINE, RECTANGLE, CIRCLE, PEN
    x = Column(Float, nullable=True)
    y = Column(Float, nullable=True)
    points = Column(JSON, nullable=True)  # PEN 전용 점들 배열
    fill = Column(String(20), nullable=True)
    stroke = Column(String(20), nullable=True)
    radius = Column(Float, nullable=True)  # CIRCLE 전용
    width = Column(Float, nullable=True)  # RECT 전용
    height = Column(Float, nullable=True)  # RECT 전용
    z_index = Column(Integer, default=0)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # 관계 설정
    layer = relationship("CanvasLayer", back_populates="objects", lazy="selectin")


class CanvasLayerComment(Base):
    """캔버스 레이어 말풍선 모델"""
    __tablename__ = "canvas_layer_comments"

    layer_comment_id = Column(BigInteger, primary_key=True, autoincrement=False)  # Redis에서 생성한 ID 사용
    canvas_layer_id = Column(BigInteger, ForeignKey("canvas_layers.canvas_layer_id"), nullable=False, index=True)
    x = Column(Float, nullable=False)
    y = Column(Float, nullable=False)
    creator_id = Column(BigInteger, ForeignKey("users.user_id"), nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    # 관계 설정
    layer = relationship("CanvasLayer", back_populates="comments")
    threads = relationship("CanvasCommentThread", back_populates="comment", cascade="all, delete-orphan")
    user = relationship("User", back_populates="layer_comment", lazy="select", uselist=False)

    @property
    def nickname(self) -> str | None:
        return self.user.nickname

    @property
    def profile_image(self) -> str | None:
        return self.user.profile_image


class CanvasCommentThread(Base):
    """캔버스 말풍선원댓글(스레드) 모델"""
    __tablename__ = "canvas_comment_threads"

    thread_id = Column(BigInteger, primary_key=True, autoincrement=True)
    layer_comment_id = Column(BigInteger, ForeignKey("canvas_layer_comments.layer_comment_id"), nullable=False,
                              index=True)
    user_id = Column(BigInteger, ForeignKey("users.user_id"), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # 관계 설정
    comment = relationship("CanvasLayerComment", back_populates="threads")
    user = relationship("User", back_populates="threads")

    @property
    def nickname(self) -> str | None:
        return self.user.nickname
    @property
    def profile_image(self) -> str | None:
        return self.user.profile_image

