"""
캔버스 관련 Pydantic 스키마
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class MediaFileResponse(BaseModel):
    """미디어 파일 응답 스키마"""
    media_id: int
    project_id: int
    message_id: Optional[int] = None
    uploader_id: int
    file_name: str
    file_url: str
    version: int
    created_at: str


class CreateCanvasRequest(BaseModel):
    """캔버스 생성 요청 스키마"""
    media_id: int
    project_id: int


class CanvasRoomResponse(BaseModel):
    """캔버스 방 응답 스키마"""
    canvas_id: int
    media_id: int
    project_id: int
    creator_id: int
    created_at: str


class LayerResponse(BaseModel):
    """레이어 응답 스키마"""
    canvas_layer_id: int
    canvas_id: int
    user_id: int
    layer_name: str
    is_visible: bool
    created_at: str


class LayerObjectRequest(BaseModel):
    """레이어 객체 생성/수정 요청 스키마"""
    object_type: str = Field(..., description="LINE, RECTANGLE, CIRCLE, PEN")
    x: Optional[float] = None
    y: Optional[float] = None
    points: Optional[List[Dict[str, float]]] = None  # PEN 전용 - float으로 변경
    fill: Optional[str] = None
    stroke: Optional[str] = None
    radius: Optional[float] = None  # CIRCLE 전용 - float으로 변경
    width: Optional[float] = None  # RECT 전용 - float으로 변경
    height: Optional[float] = None  # RECT 전용 - float으로 변경
    z_index: int = 0


class LayerObjectResponse(BaseModel):
    """레이어 객체 응답 스키마"""
    canvas_layer_object_id: int
    canvas_layer_id: int
    object_type: str
    x: Optional[float] = None
    y: Optional[float] = None
    points: Optional[List[Dict[str, float]]] = None  # float으로 변경
    fill: Optional[str] = None
    stroke: Optional[str] = None
    radius: Optional[float] = None  # float으로 변경
    width: Optional[float] = None  # float으로 변경
    height: Optional[float] = None  # float으로 변경
    z_index: int
    created_at: str
    updated_at: str


class LayerCommentResponse(BaseModel):
    """레이어 말풍선 응답 스키마"""
    layer_comment_id: int
    canvas_layer_id: int
    x: int
    y: int
    creator_id: int
    profile_image: Optional[str] = None
    content: str
    created_at: str
    threads: List[Dict[str, Any]] = []


class LayerWithObjectsResponse(BaseModel):
    """레이어와 객체를 포함한 응답 스키마"""
    canvas_layer_id: int
    canvas_id: int
    user_id: int
    layer_name: str
    is_visible: bool
    created_at: str
    objects: List[LayerObjectResponse]
    comments: List[LayerCommentResponse] = []  # 말풍선 필드 추가


class CanvasAllDataResponse(BaseModel):
    """캔버스 전체 데이터 응답 스키마"""
    canvas_id: int
    media_id: int
    creator_id: int
    project_id: int
    created_at: str
    layers: List[LayerWithObjectsResponse]
    total_layers: int
    total_objects: int
    total_comments: int = 0  # 전체 말풍선 개수 필드 추가


class LayerToggleRequest(BaseModel):
    """레이어 토글 요청 스키마"""
    is_visible: bool


class CanvasLayersDetailResponse(BaseModel):
    """캔버스 레이어 상세 응답 (객체 포함)"""
    layer: LayerResponse
    objects: List[LayerObjectResponse]
    object_count: int


class CanvasFullResponse(BaseModel):
    """캔버스 전체 정보 응답"""
    canvas: CanvasRoomResponse
    media: MediaFileResponse
    layers: List[CanvasLayersDetailResponse]


class CompositeImageRequest(BaseModel):
    """이미지 합성 요청 스키마"""
    layer_ids: List[int] = Field(..., description="합성할 레이어 ID 목록 (말풍선은 자동 제외)")
    frontend_canvas_width: int = Field(default=1024, description="프론트엔드 캔버스 너비 (좌표 스케일링용)")
    frontend_canvas_height: int = Field(default=768, description="프론트엔드 캔버스 높이 (좌표 스케일링용)")


class CompositeImageResponse(BaseModel):
    """이미지 합성 응답 스키마"""
    image_base64: str = Field(..., description="합성된 이미지 (Base64 인코딩, data:image/png;base64,{data} 형식)")
    original_width: int = Field(..., description="원본 이미지 너비")
    original_height: int = Field(..., description="원본 이미지 높이")
    layers_used: int = Field(..., description="사용된 레이어 개수")
    objects_used: int = Field(..., description="사용된 객체 개수")
