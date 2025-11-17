"""
캔버스 관련 API 라우터
===================

캔버스(이미지 피드백)와 관련된 REST API 엔드포인트를 정의합니다.
"""

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from sqlalchemy.orm import selectinload
import sys
from pathlib import Path

# BackEnd 디렉토리를 Python path에 추가
project_root = Path(__file__).parent.parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from db.database import get_db
from datetime import datetime
from models.canvas import MediaFile, CanvasRoom, CanvasLayer, CanvasLayerObject, CanvasLayerComment, CanvasCommentThread
from schemas.canvas_schemas import (
    MediaFileResponse, CreateCanvasRequest, CanvasRoomResponse,
    LayerResponse, LayerObjectRequest, LayerObjectResponse,
    LayerToggleRequest, CanvasLayersDetailResponse, CanvasFullResponse,
    CanvasAllDataResponse, CompositeImageRequest, CompositeImageResponse
)
from core.config import settings
from typing import List, Optional
import logging
import json
import base64
import io
import httpx
from PIL import Image, ImageDraw

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/projects/{project_id}/media", response_model=List[MediaFileResponse])
async def get_project_media_files(
    project_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    프로젝트(채팅방)의 모든 이미지 목록 조회
    
    Args:
        project_id: 프로젝트 ID
        db: 데이터베이스 세션
        
    Returns:
        List[MediaFileResponse]: 이미지 목록 (최신순)
    """
    try:
        query = select(MediaFile).where(
            MediaFile.project_id == project_id
        ).order_by(MediaFile.created_at.desc())
        
        result = await db.execute(query)
        media_files = result.scalars().all()
        
        media_list = []
        for media in media_files:
            media_list.append({
                "media_id": media.id,
                "project_id": media.project_id,
                "message_id": media.message_id,
                "uploader_id": media.uploader_id,
                "file_name": media.file_name,
                "file_url": media.file_url,
                "version": media.version,
                "created_at": media.created_at.isoformat() if media.created_at else None
            })
        
        return media_list
        
    except Exception as e:
        logger.error(f"❌ 이미지 목록 조회 실패: {e}")
        raise HTTPException(status_code=500, detail=f"이미지 목록 조회 실패: {str(e)}")


@router.get("/media/{media_id}", response_model=MediaFileResponse)
async def get_media_file(
    media_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    미디어 파일 정보 조회
    
    Args:
        media_id: 미디어 파일 ID
        db: 데이터베이스 세션
        
    Returns:
        MediaFileResponse: 미디어 파일 정보
    """
    try:
        query = select(MediaFile).where(MediaFile.id == media_id)
        result = await db.execute(query)
        media = result.scalar_one_or_none()
        
        if not media:
            raise HTTPException(status_code=404, detail="미디어 파일을 찾을 수 없습니다")
        
        return {
            "media_id": media.id,
            "project_id": media.project_id,
            "message_id": media.message_id,
            "uploader_id": media.uploader_id,
            "file_name": media.file_name,
            "file_url": media.file_url,
            "version": media.version,
            "created_at": media.created_at.isoformat() if media.created_at else None
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 미디어 파일 조회 실패: {e}")
        raise HTTPException(status_code=500, detail=f"미디어 파일 조회 실패: {str(e)}")


@router.post("/create", response_model=CanvasRoomResponse)
async def create_canvas_room(
    request: CreateCanvasRequest,
    user_id: int,  # TODO: 인증된 사용자 ID (쿼리 파라미터, 추후 JWT로 변경)
    db: AsyncSession = Depends(get_db)
):
    """
    캔버스 방 생성 (이미지에 대한 피드백 방 생성)
    
    Args:
        request: 캔버스 생성 요청
        user_id: 생성자 ID
        db: 데이터베이스 세션
        
    Returns:
        CanvasRoomResponse: 생성된 캔버스 정보
    """
    try:
        # 미디어 파일 존재 확인
        media_query = select(MediaFile).where(MediaFile.id == request.media_id)
        media_result = await db.execute(media_query)
        media = media_result.scalar_one_or_none()
        
        if not media:
            raise HTTPException(status_code=404, detail="미디어 파일을 찾을 수 없습니다")
        
        # 이미 캔버스가 존재하는지 확인
        existing_query = select(CanvasRoom).where(CanvasRoom.media_id == request.media_id)
        existing_result = await db.execute(existing_query)
        existing = existing_result.scalar_one_or_none()
        
        if existing:
            return {
                "canvas_id": existing.canvas_id,
                "media_id": existing.media_id,
                "project_id": existing.project_id,
                "creator_id": existing.creator_id,
                "created_at": existing.created_at.isoformat() if existing.created_at else None
            }
        
        # 캔버스 방 생성
        canvas = CanvasRoom(
            media_id=request.media_id,
            project_id=request.project_id,
            creator_id=user_id
        )
        
        db.add(canvas)
        await db.commit()
        await db.refresh(canvas)
        
        logger.info(f"✅ 캔버스 방 생성 완료: canvas_id={canvas.canvas_id}, media_id={request.media_id}")
        
        return {
            "canvas_id": canvas.canvas_id,
            "media_id": canvas.media_id,
            "project_id": canvas.project_id,
            "creator_id": canvas.creator_id,
            "created_at": canvas.created_at.isoformat() if canvas.created_at else None
        }
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"❌ 캔버스 방 생성 실패: {e}")
        raise HTTPException(status_code=500, detail=f"캔버스 방 생성 실패: {str(e)}")


@router.get("/{canvas_id}", response_model=CanvasRoomResponse)
async def get_canvas_room(
    canvas_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    캔버스 방 정보 조회
    
    Args:
        canvas_id: 캔버스 ID
        db: 데이터베이스 세션
        
    Returns:
        CanvasRoomResponse: 캔버스 방 정보
    """
    try:
        query = select(CanvasRoom).where(CanvasRoom.canvas_id == canvas_id)
        result = await db.execute(query)
        canvas = result.scalar_one_or_none()
        
        if not canvas:
            raise HTTPException(status_code=404, detail="캔버스 방을 찾을 수 없습니다")
        
        return {
            "canvas_id": canvas.canvas_id,
            "media_id": canvas.media_id,
            "project_id": canvas.project_id,
            "creator_id": canvas.creator_id,
            "created_at": canvas.created_at.isoformat() if canvas.created_at else None
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 캔버스 방 조회 실패: {e}")
        raise HTTPException(status_code=500, detail=f"캔버스 방 조회 실패: {str(e)}")


@router.get("/{canvas_id}/layers", response_model=List[LayerResponse])
async def get_canvas_layers(
    canvas_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    캔버스 레이어 목록 조회
    
    Args:
        canvas_id: 캔버스 ID
        db: 데이터베이스 세션
        
    Returns:
        List[LayerResponse]: 레이어 목록
    """
    try:
        query = select(CanvasLayer).where(CanvasLayer.canvas_id == canvas_id)
        result = await db.execute(query)
        layers = result.scalars().all()
        
        layer_list = []
        for layer in layers:
            layer_list.append({
                "canvas_layer_id": layer.canvas_layer_id,
                "canvas_id": layer.canvas_id,
                "user_id": layer.user_id,
                "layer_name": layer.layer_name,
                "is_visible": layer.is_visible,
                "created_at": layer.created_at.isoformat() if layer.created_at else None
            })
        
        return layer_list
        
    except Exception as e:
        logger.error(f"❌ 레이어 목록 조회 실패: {e}")
        raise HTTPException(status_code=500, detail=f"레이어 목록 조회 실패: {str(e)}")


@router.get("/{canvas_id}/all", response_model=CanvasAllDataResponse)
async def get_canvas_all_data(
    canvas_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    캔버스의 모든 데이터 조회 (레이어 + 객체)
    
    Args:
        canvas_id: 캔버스 ID
        db: 데이터베이스 세션
        
    Returns:
        CanvasAllDataResponse: 캔버스의 모든 레이어와 객체 정보
    """
    try:
        logger.info(f"🔍 캔버스 전체 데이터 조회 시작: canvas_id={canvas_id}")
        
        # 1. 캔버스 방 정보 조회
        try:
            canvas_query = select(CanvasRoom).where(CanvasRoom.canvas_id == canvas_id)
            canvas_result = await db.execute(canvas_query)
            canvas = canvas_result.scalar_one_or_none()
            
            if not canvas:
                logger.warning(f"⚠️ 캔버스 방을 찾을 수 없음: canvas_id={canvas_id}")
                raise HTTPException(status_code=404, detail="캔버스 방을 찾을 수 없습니다.")
            
            logger.info(f"✅ 캔버스 방 조회 완료: canvas_id={canvas_id}, media_id={canvas.media_id}")
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"❌ 캔버스 방 조회 실패: {e}")
            raise HTTPException(status_code=500, detail=f"캔버스 방 조회 실패: {str(e)}")
        
        # 2. 모든 레이어 조회
        try:
            layers_query = select(CanvasLayer).where(
                CanvasLayer.canvas_id == canvas_id
            ).order_by(CanvasLayer.created_at)
            
            layers_result = await db.execute(layers_query)
            layers = layers_result.scalars().all()
            logger.info(f"✅ 레이어 조회 완료: canvas_id={canvas_id}, 레이어 개수={len(layers)}")
        except Exception as e:
            logger.error(f"❌ 레이어 조회 실패: {e}")
            import traceback
            logger.error(f"❌ 레이어 조회 상세 에러:\n{traceback.format_exc()}")
            raise HTTPException(status_code=500, detail=f"레이어 조회 실패: {str(e)}")
        
        # 3. 각 레이어별 객체 조회
        layers_data = []
        for layer_idx, layer in enumerate(layers):
            try:
                logger.debug(f"🔍 레이어 {layer_idx+1}/{len(layers)} 처리 시작: layer_id={layer.canvas_layer_id}")
                
                # 레이어의 모든 객체 조회
                try:
                    objects_query = select(CanvasLayerObject).where(
                        CanvasLayerObject.canvas_layer_id == layer.canvas_layer_id
                    ).order_by(CanvasLayerObject.z_index)
                    
                    objects_result = await db.execute(objects_query)
                    objects = objects_result.scalars().all()
                    logger.debug(f"✅ 레이어 {layer.canvas_layer_id} 객체 조회 완료: 객체 개수={len(objects)}")
                except Exception as query_error:
                    logger.error(f"❌ 레이어 {layer.canvas_layer_id} 객체 조회 실패: {query_error}")
                    # 객체 조회 실패 시 빈 리스트로 처리
                    objects = []
                
                # 레이어의 모든 말풍선 조회
                comments_data = []
                try:
                    comments_query = select(CanvasLayerComment).where(
                        CanvasLayerComment.canvas_layer_id == layer.canvas_layer_id
                    ).order_by(CanvasLayerComment.created_at)
                    
                    comments_result = await db.execute(comments_query)
                    comments = comments_result.scalars().all()
                    logger.info(f"🔍 레이어 {layer.canvas_layer_id} 말풍선 조회: {len(comments)}개 발견")
                    
                    # 각 말풍선의 댓글(thread)도 조회
                    for comment in comments:
                        try:
                            threads_query = select(CanvasCommentThread).where(
                                CanvasCommentThread.layer_comment_id == comment.layer_comment_id
                            ).order_by(CanvasCommentThread.created_at)
                            
                            threads_result = await db.execute(threads_query)
                            threads = threads_result.scalars().all()
                            
                            threads_data = []
                            first_content = ''  # 첫 번째 댓글의 content (말풍선 표시용)
                            
                            # user_id 목록 수집
                            user_ids = [thread.user_id for thread in threads]
                            
                            # users 테이블에서 프로필 이미지 조회
                            from models.user import User
                            users_query = select(User.user_id, User.profile_image).where(
                                User.user_id.in_(user_ids) if user_ids else False
                            )
                            users_result = await db.execute(users_query)
                            users_dict = {user.user_id: user.profile_image for user in users_result.all()}
                            
                            for thread in threads:
                                profile_image = users_dict.get(thread.user_id)
                                threads_data.append({
                                    "thread_id": thread.thread_id,
                                    "user_id": thread.user_id,
                                    "profile_image": profile_image,  # 프로필 이미지 포함
                                    "content": thread.content,
                                    "created_at": thread.created_at.isoformat() if thread.created_at else None
                                })
                                # 첫 번째 댓글의 content를 저장 (말풍선 표시용)
                                if not first_content:
                                    first_content = thread.content
                            
                            comments_data.append({
                                "layer_comment_id": comment.layer_comment_id,
                                "canvas_layer_id": comment.canvas_layer_id,
                                "x": comment.x,
                                "y": comment.y,
                                "creator_id": comment.creator_id,
                                "profile_image": comment.profile_image,  # 프로필 이미지 포함
                                "content": first_content,  # 첫 번째 댓글의 content (말풍선 표시용)
                                "created_at": comment.created_at.isoformat() if comment.created_at else None,
                                "threads": threads_data
                            })
                        except Exception as thread_error:
                            logger.warning(f"⚠️ 말풍선 {comment.layer_comment_id}의 댓글 조회 실패: {thread_error}")
                            # 댓글 조회 실패 시 빈 댓글 배열로 처리
                            comments_data.append({
                                "layer_comment_id": comment.layer_comment_id,
                                "canvas_layer_id": comment.canvas_layer_id,
                                "x": comment.x,
                                "y": comment.y,
                                "creator_id": comment.creator_id,
                                "profile_image": comment.profile_image,  # 프로필 이미지 포함
                                "content": '',  # 댓글이 없으면 빈 문자열
                                "created_at": comment.created_at.isoformat() if comment.created_at else None,
                                "threads": []
                            })
                    
                    logger.info(f"✅ 레이어 {layer.canvas_layer_id} 말풍선 조회 완료: 말풍선 개수={len(comments_data)}")
                    if len(comments_data) > 0:
                        logger.info(f"📝 조회된 말풍선 ID 목록: {[c['layer_comment_id'] for c in comments_data]}")
                except Exception as comments_error:
                    logger.error(f"❌ 레이어 {layer.canvas_layer_id} 말풍선 조회 실패: {comments_error}")
                    import traceback
                    logger.error(traceback.format_exc())
                    # 말풍선 조회 실패 시 빈 리스트로 처리
                    comments_data = []
                
                # 객체 데이터 변환
                objects_data = []
                for obj in objects:
                    try:
                        # points가 JSON 타입인 경우, 이미 dict/list 형태일 수 있음
                        # None이거나 빈 값이면 그대로 사용
                        points_data = obj.points
                        if points_data is not None:
                            if isinstance(points_data, str):
                                # 문자열인 경우 JSON 파싱 시도
                                try:
                                    points_data = json.loads(points_data)
                                except (json.JSONDecodeError, TypeError) as parse_error:
                                    logger.warning(f"⚠️ points JSON 파싱 실패: object_id={obj.canvas_layer_object_id}, error={parse_error}, points={points_data[:100] if len(str(points_data)) > 100 else points_data}")
                                    points_data = None
                            # 이미 dict/list 형태면 그대로 사용
                            # 그 외의 타입은 None으로 처리
                            elif not isinstance(points_data, (dict, list)):
                                logger.warning(f"⚠️ points 타입 이상: object_id={obj.canvas_layer_object_id}, type={type(points_data)}")
                                points_data = None
                            
                            # points 배열의 x, y 값을 int로 변환 (float인 경우 반올림)
                            if isinstance(points_data, list):
                                normalized_points = []
                                for point in points_data:
                                    if isinstance(point, dict):
                                        normalized_point = {}
                                        if 'x' in point:
                                            # float인 경우 반올림하여 int로 변환
                                            x_val = point['x']
                                            normalized_point['x'] = int(round(x_val)) if isinstance(x_val, (int, float)) else x_val
                                        if 'y' in point:
                                            # float인 경우 반올림하여 int로 변환
                                            y_val = point['y']
                                            normalized_point['y'] = int(round(y_val)) if isinstance(y_val, (int, float)) else y_val
                                        normalized_points.append(normalized_point)
                                    else:
                                        normalized_points.append(point)
                                points_data = normalized_points
                        
                        # 날짜 필드 안전하게 처리
                        try:
                            created_at_str = obj.created_at.isoformat() if obj.created_at else None
                        except Exception as date_error:
                            logger.warning(f"⚠️ created_at 변환 실패: object_id={obj.canvas_layer_object_id}, error={date_error}")
                            created_at_str = None
                        
                        try:
                            updated_at_str = obj.updated_at.isoformat() if obj.updated_at else None
                        except Exception as date_error:
                            logger.warning(f"⚠️ updated_at 변환 실패: object_id={obj.canvas_layer_object_id}, error={date_error}")
                            updated_at_str = None
                        
                        objects_data.append({
                            "canvas_layer_object_id": obj.canvas_layer_object_id,
                            "canvas_layer_id": layer.canvas_layer_id,  # 필수 필드 추가
                            "object_type": obj.object_type,
                            "x": int(round(obj.x)) if obj.x is not None and isinstance(obj.x, (int, float)) else obj.x,
                            "y": int(round(obj.y)) if obj.y is not None and isinstance(obj.y, (int, float)) else obj.y,
                            "points": points_data,
                            "fill": obj.fill,
                            "stroke": obj.stroke,
                            "radius": int(round(obj.radius)) if obj.radius is not None and isinstance(obj.radius, (int, float)) else obj.radius,
                            "width": int(round(obj.width)) if obj.width is not None and isinstance(obj.width, (int, float)) else obj.width,
                            "height": int(round(obj.height)) if obj.height is not None and isinstance(obj.height, (int, float)) else obj.height,
                            "z_index": obj.z_index if obj.z_index is not None else 0,
                            "created_at": created_at_str,
                            "updated_at": updated_at_str
                        })
                    except Exception as obj_error:
                        logger.error(f"❌ 객체 데이터 변환 실패: object_id={obj.canvas_layer_object_id if hasattr(obj, 'canvas_layer_object_id') else 'unknown'}, error={obj_error}")
                        import traceback
                        logger.error(f"❌ 객체 변환 상세 에러:\n{traceback.format_exc()}")
                        # 해당 객체만 건너뛰고 계속 진행
                        continue
                
                # 레이어 데이터 변환
                try:
                    layer_created_at = None
                    if layer.created_at:
                        try:
                            layer_created_at = layer.created_at.isoformat()
                        except Exception as date_error:
                            logger.warning(f"⚠️ 레이어 created_at 변환 실패: layer_id={layer.canvas_layer_id}, error={date_error}")
                    
                    # DB에서 로드한 객체들을 Redis에 저장 (삭제를 위해 canvas_layer_object_id 포함)
                    # Redis는 캐시이므로 DB 조회 후 캐시 업데이트
                    if objects_data:
                        try:
                            from redis_service import get_redis_service
                            redis_service = get_redis_service()
                            
                            for obj_data in objects_data:
                                # Redis에 canvas_layer_object_id를 포함하여 저장
                                if obj_data.get('canvas_layer_object_id'):
                                    canvas_obj_for_redis = {
                                        "canvas_layer_object_id": obj_data.get('canvas_layer_object_id'),
                                        "canvas_layer_id": obj_data.get('canvas_layer_id'),
                                        "user_id": layer.user_id,
                                        "object_type": obj_data.get('object_type'),
                                        "x": obj_data.get('x'),
                                        "y": obj_data.get('y'),
                                        "points": obj_data.get('points'),
                                        "fill": obj_data.get('fill'),
                                        "stroke": obj_data.get('stroke'),
                                        "radius": obj_data.get('radius'),
                                        "width": obj_data.get('width'),
                                        "height": obj_data.get('height'),
                                        "z_index": obj_data.get('z_index', 0),
                                        "timestamp": obj_data.get('created_at', datetime.now().isoformat())
                                    }
                                    
                                    await redis_service.add_canvas_object_to_cache(
                                        canvas_id=canvas_id,
                                        layer_id=layer.canvas_layer_id,
                                        canvas_object=canvas_obj_for_redis
                                    )
                            
                            logger.debug(f"✅ DB에서 로드한 객체를 Redis에 저장: layer_id={layer.canvas_layer_id}, 객체 개수={len(objects_data)}")
                        except Exception as redis_error:
                            logger.warning(f"⚠️ Redis 저장 실패 (무시): {redis_error}")
                            # Redis 실패는 무시하고 계속 진행
                    
                    # 디버깅: 말풍선 데이터 확인
                    logger.info(f"🔍 레이어 {layer.canvas_layer_id} 최종 데이터: 객체={len(objects_data)}개, 말풍선={len(comments_data)}개")
                    if len(comments_data) > 0:
                        logger.info(f"📝 레이어 {layer.canvas_layer_id} 말풍선 데이터: {[c['layer_comment_id'] for c in comments_data]}")
                    
                    # comments 필드가 항상 포함되도록 보장
                    layer_data = {
                        "canvas_layer_id": layer.canvas_layer_id,
                        "canvas_id": layer.canvas_id,
                        "user_id": layer.user_id,
                        "layer_name": layer.layer_name or "",
                        "is_visible": layer.is_visible if layer.is_visible is not None else True,
                        "created_at": layer_created_at,
                        "objects": objects_data,
                        "comments": comments_data  # 말풍선 데이터 추가 (항상 포함)
                    }
                    layers_data.append(layer_data)
                    logger.info(f"✅ 레이어 {layer.canvas_layer_id} 처리 완료: 객체 {len(objects_data)}개, 말풍선 {len(comments_data)}개")
                    logger.info(f"🔍 레이어 {layer.canvas_layer_id} 추가된 데이터 구조: keys={list(layer_data.keys())}, comments 필드 존재={('comments' in layer_data)}, comments 개수={len(layer_data.get('comments', []))}")
                except Exception as layer_error:
                    logger.error(f"❌ 레이어 데이터 변환 실패: layer_id={layer.canvas_layer_id if hasattr(layer, 'canvas_layer_id') else 'unknown'}, error={layer_error}")
                    import traceback
                    logger.error(f"❌ 레이어 변환 상세 에러:\n{traceback.format_exc()}")
                    # 해당 레이어만 건너뛰고 계속 진행
                    continue
            except Exception as layer_loop_error:
                logger.error(f"❌ 레이어 처리 중 예외 발생: layer_id={layer.canvas_layer_id if hasattr(layer, 'canvas_layer_id') else 'unknown'}, error={layer_loop_error}")
                import traceback
                logger.error(f"❌ 레이어 처리 상세 에러:\n{traceback.format_exc()}")
                # 해당 레이어만 건너뛰고 계속 진행
                continue
        
        # 전체 말풍선 개수 계산
        total_comments = sum(len(layer.get("comments", [])) for layer in layers_data)
        
        # 디버깅: 최종 응답 데이터 확인
        logger.info(f"🔍 최종 응답 데이터 검증:")
        for layer in layers_data:
            comments_count = len(layer.get("comments", []))
            logger.info(f"   레이어 {layer['canvas_layer_id']}: comments 필드={comments_count}개, keys={list(layer.keys())}")
            if comments_count > 0:
                logger.info(f"   레이어 {layer['canvas_layer_id']} 말풍선 ID: {[c.get('layer_comment_id') for c in layer.get('comments', [])]}")
        
        logger.info(f"✅ 캔버스 전체 데이터 조회 완료: canvas_id={canvas_id}, 레이어={len(layers_data)}개, 객체={sum(len(layer['objects']) for layer in layers_data)}개, 말풍선={total_comments}개")
        
        # 최종 응답 전 검증: 모든 레이어에 comments 필드가 있는지 확인
        for layer in layers_data:
            if 'comments' not in layer:
                logger.error(f"❌ 레이어 {layer.get('canvas_layer_id')}에 comments 필드가 없습니다! 강제로 추가합니다.")
                layer['comments'] = []
        
        response_data = {
            "canvas_id": canvas.canvas_id,
            "media_id": canvas.media_id,
            "creator_id": canvas.creator_id,
            "project_id": canvas.project_id,
            "created_at": canvas.created_at.isoformat() if canvas.created_at else None,
            "layers": layers_data,
            "total_layers": len(layers_data),
            "total_objects": sum(len(layer["objects"]) for layer in layers_data),
            "total_comments": total_comments  # 전체 말풍선 개수 추가
        }
        
        # JSON 직렬화 전 최종 검증
        logger.info(f"🔍 JSON 직렬화 전 검증: layers[0]에 comments 필드 존재 여부={('comments' in response_data['layers'][0]) if response_data['layers'] else 'N/A'}")
        
        return response_data
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 캔버스 전체 데이터 조회 실패: {e}")
        import traceback
        logger.error(f"❌ 상세 에러 정보:\n{traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"캔버스 전체 데이터 조회 실패: {str(e)}")


async def get_layer_objects(
    layer_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    레이어 객체 목록 조회
    
    Args:
        layer_id: 레이어 ID
        db: 데이터베이스 세션
        
    Returns:
        List[LayerObjectResponse]: 레이어 객체 목록
    """
    try:
        query = select(CanvasLayerObject).where(
            CanvasLayerObject.canvas_layer_id == layer_id
        ).order_by(CanvasLayerObject.z_index)
        
        result = await db.execute(query)
        objects = result.scalars().all()
        
        object_list = []
        for obj in objects:
            try:
                # points가 JSON 타입인 경우, 이미 dict/list 형태일 수 있음
                # None이거나 빈 값이면 그대로 사용
                points_data = obj.points
                if points_data is not None and isinstance(points_data, str):
                    # 문자열인 경우 JSON 파싱 시도
                    try:
                        points_data = json.loads(points_data)
                    except (json.JSONDecodeError, TypeError):
                        points_data = None
                
                object_list.append({
                    "canvas_layer_object_id": obj.canvas_layer_object_id,
                    "canvas_layer_id": obj.canvas_layer_id,
                    "object_type": obj.object_type,
                    "x": obj.x,
                    "y": obj.y,
                    "points": points_data,
                    "fill": obj.fill,
                    "stroke": obj.stroke,
                    "radius": obj.radius,
                    "width": obj.width,
                    "height": obj.height,
                    "z_index": obj.z_index,
                    "created_at": obj.created_at.isoformat() if obj.created_at else None,
                    "updated_at": obj.updated_at.isoformat() if obj.updated_at else None
                })
            except Exception as obj_error:
                logger.error(f"❌ 객체 데이터 변환 실패: object_id={obj.canvas_layer_object_id}, error={obj_error}")
                # 해당 객체만 건너뛰고 계속 진행
                continue
        
        return object_list
        
    except Exception as e:
        logger.error(f"❌ 레이어 객체 조회 실패: {e}")
        raise HTTPException(status_code=500, detail=f"레이어 객체 조회 실패: {str(e)}")


@router.put("/layers/{layer_id}/toggle")
async def toggle_layer_visibility(
    layer_id: int,
    request: LayerToggleRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    레이어 표시/숨김 토글 (공유 설정용)
    
    ⚠️ 주의사항:
    - 이 API는 레이어 소유자가 숨기면 **모든 사용자에게 공유**되는 설정입니다.
    - 프론트엔드에서 각 사용자가 개인적으로 레이어를 숨기는 경우에는 이 API를 사용하지 않아도 됩니다.
    
    사용 시나리오:
    1. 공유 설정 (이 API 사용): 레이어 소유자가 숨기면 모든 사용자에게 숨겨짐
       - 예: "사용자 A의 레이어를 완전히 숨기고 싶을 때"
       - 백엔드에 저장되므로 새로고침해도 숨김 상태 유지
       - Socket.IO로 실시간 동기화 가능
    
    2. 개인 설정 (프론트엔드만): 각 사용자가 자신의 화면에서만 숨김
       - 프론트엔드에서 useState 또는 localStorage로 관리
       - 백엔드 API 호출 불필요
    
    현재는 공유 설정이 필요하지 않을 수 있지만, 향후 요구사항 변경을 대비해 유지합니다.
    
    Args:
        layer_id: 레이어 ID
        request: 토글 요청 (is_visible)
        db: 데이터베이스 세션
        
    Returns:
        dict: 토글 결과
    """
    try:
        query = select(CanvasLayer).where(CanvasLayer.canvas_layer_id == layer_id)
        result = await db.execute(query)
        layer = result.scalar_one_or_none()
        
        if not layer:
            raise HTTPException(status_code=404, detail="레이어를 찾을 수 없습니다")
        
        layer.is_visible = request.is_visible
        await db.commit()
        
        return {
            "status": "success",
            "message": f"레이어가 {'표시' if request.is_visible else '숨김'} 처리되었습니다.",
            "layer_id": layer_id,
            "is_visible": request.is_visible
        }
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"❌ 레이어 토글 실패: {e}")
        raise HTTPException(status_code=500, detail=f"레이어 토글 실패: {str(e)}")


@router.get("/{canvas_id}/redis")
async def get_canvas_redis_objects(
    canvas_id: int,
    layer_id: Optional[int] = None,
    db: AsyncSession = Depends(get_db)
):
    """
    Redis에서 캔버스 객체 조회 (테스트용)
    
    Args:
        canvas_id: 캔버스 ID
        layer_id: 레이어 ID (선택사항, 없으면 모든 레이어)
        db: 데이터베이스 세션
        
    Returns:
        dict: Redis에서 조회한 캔버스 객체 목록
    """
    try:
        from redis_service import get_redis_service
        
        redis_service = get_redis_service()
        
        if layer_id:
            # 특정 레이어만 조회
            objects = await redis_service.get_canvas_objects(canvas_id, layer_id)
            return {
                "canvas_id": canvas_id,
                "layer_id": layer_id,
                "objects": objects or [],
                "source": "redis"
            }
        else:
            # 모든 레이어 조회
            query = select(CanvasLayer).where(CanvasLayer.canvas_id == canvas_id)
            result = await db.execute(query)
            layers = result.scalars().all()
            
            all_objects = {}
            for layer in layers:
                objects = await redis_service.get_canvas_objects(canvas_id, layer.canvas_layer_id)
                if objects:
                    all_objects[f"layer_{layer.canvas_layer_id}"] = {
                        "layer_id": layer.canvas_layer_id,
                        "user_id": layer.user_id,
                        "objects": objects
                    }
            
            return {
                "canvas_id": canvas_id,
                "layers": all_objects,
                "source": "redis"
            }
            
    except Exception as e:
        logger.error(f"❌ Redis 조회 실패: {e}")
        raise HTTPException(status_code=500, detail=f"Redis 조회 실패: {str(e)}")


@router.get("/{canvas_id}/mysql")
async def get_canvas_mysql_objects(
    canvas_id: int,
    layer_id: Optional[int] = None,
    db: AsyncSession = Depends(get_db)
):
    """
    MySQL에서 캔버스 객체 조회 (테스트용)
    
    Args:
        canvas_id: 캔버스 ID
        layer_id: 레이어 ID (선택사항, 없으면 모든 레이어)
        db: 데이터베이스 세션
        
    Returns:
        dict: MySQL에서 조회한 캔버스 객체 목록
    """
    try:
        if layer_id:
            # 특정 레이어만 조회
            query = select(CanvasLayerObject).where(
                CanvasLayerObject.canvas_layer_id == layer_id
            ).order_by(CanvasLayerObject.created_at.desc())
            result = await db.execute(query)
            objects = result.scalars().all()
            
            object_list = []
            for obj in objects:
                object_list.append({
                    "canvas_layer_object_id": obj.canvas_layer_object_id,
                    "canvas_layer_id": obj.canvas_layer_id,
                    "object_type": obj.object_type,
                    "x": obj.x,
                    "y": obj.y,
                    "points": obj.points,
                    "fill": obj.fill,
                    "stroke": obj.stroke,
                    "radius": obj.radius,
                    "width": obj.width,
                    "height": obj.height,
                    "z_index": obj.z_index,
                    "created_at": obj.created_at.isoformat() if obj.created_at else None
                })
            
            return {
                "canvas_id": canvas_id,
                "layer_id": layer_id,
                "objects": object_list,
                "count": len(object_list),
                "source": "mysql"
            }
        else:
            # 모든 레이어 조회
            query = select(CanvasLayer).where(CanvasLayer.canvas_id == canvas_id)
            result = await db.execute(query)
            layers = result.scalars().all()
            
            all_objects = {}
            for layer in layers:
                obj_query = select(CanvasLayerObject).where(
                    CanvasLayerObject.canvas_layer_id == layer.canvas_layer_id
                ).order_by(CanvasLayerObject.created_at.desc())
                obj_result = await db.execute(obj_query)
                objects = obj_result.scalars().all()
                
                object_list = []
                for obj in objects:
                    object_list.append({
                        "canvas_layer_object_id": obj.canvas_layer_object_id,
                        "object_type": obj.object_type,
                        "x": obj.x,
                        "y": obj.y,
                        "points": obj.points,
                        "fill": obj.fill,
                        "stroke": obj.stroke,
                        "radius": obj.radius,
                        "width": obj.width,
                        "height": obj.height,
                        "z_index": obj.z_index,
                        "created_at": obj.created_at.isoformat() if obj.created_at else None
                    })
                
                all_objects[f"layer_{layer.canvas_layer_id}"] = {
                    "layer_id": layer.canvas_layer_id,
                    "user_id": layer.user_id,
                    "objects": object_list,
                    "count": len(object_list)
                }
            
            return {
                "canvas_id": canvas_id,
                "layers": all_objects,
                "source": "mysql"
            }
            
    except Exception as e:
        logger.error(f"❌ MySQL 조회 실패: {e}")
        raise HTTPException(status_code=500, detail=f"MySQL 조회 실패: {str(e)}")


@router.post("/{canvas_id}/composite", response_model=CompositeImageResponse)
async def composite_canvas_image(
    canvas_id: int,
    request: CompositeImageRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    캔버스 이미지 합성 API
    
    원본 이미지와 선택한 레이어의 객체들을 합성하여 최종 이미지를 생성합니다.
    말풍선(comments)은 자동으로 제외됩니다.
    
    Args:
        canvas_id: 캔버스 ID
        request: 합성 요청 (레이어 ID 목록, 프론트엔드 캔버스 크기)
        db: 데이터베이스 세션
        
    Returns:
        CompositeImageResponse: 합성된 이미지 (Base64 인코딩)
    """
    try:
        logger.info(f"🎨 이미지 합성 시작: canvas_id={canvas_id}, layer_ids={request.layer_ids}")
        
        # 1. 캔버스 방 정보 조회 (원본 이미지 URL 포함)
        canvas_query = select(CanvasRoom).where(CanvasRoom.canvas_id == canvas_id)
        canvas_result = await db.execute(canvas_query)
        canvas = canvas_result.scalar_one_or_none()
        
        if not canvas:
            raise HTTPException(status_code=404, detail="캔버스 방을 찾을 수 없습니다.")
        
        if not canvas.file_url:
            raise HTTPException(status_code=400, detail="캔버스에 원본 이미지가 없습니다.")
        
        # 2. 원본 이미지 다운로드
        # file_url 형식 확인 및 URL 구성
        # MEDIA_FILE_BASE_URL 우선 사용, 없으면 MEDIA_BASE_URL에서 /api 제거, 둘 다 없으면 기본값
        if settings.MEDIA_FILE_BASE_URL:
            # 정적 파일 서버 URL 직접 사용
            media_base_url = settings.MEDIA_FILE_BASE_URL.rstrip('/')
        elif settings.MEDIA_BASE_URL:
            # MEDIA_BASE_URL에서 /api를 제거하여 정적 파일 서버 URL로 사용
            # 예: http://media-producer:8080/api -> http://media-producer:8080
            base_url = settings.MEDIA_BASE_URL.rstrip('/')
            if base_url.endswith('/api'):
                media_base_url = base_url[:-4]  # '/api' 제거
            else:
                media_base_url = base_url
        else:
            # 기본값: 운영 환경 도메인 (nginx를 통해 제공)
            media_base_url = "https://ssafy-playcon.co.kr"
        file_url = canvas.file_url
        
        # file_url이 이미 전체 URL인 경우
        if file_url.startswith("http://") or file_url.startswith("https://"):
            image_url = file_url
        # file_url이 /로 시작하는 경우 (상대 경로)
        elif file_url.startswith("/"):
            image_url = f"{media_base_url}{file_url}"
        # file_url이 파일명만 있는 경우 (MediaFile 형식)
        else:
            # MediaFile을 조회하여 정확한 file_url 가져오기
            try:
                media_query = select(MediaFile).where(MediaFile.id == canvas.media_id)
                media_result = await db.execute(media_query)
                media_file = media_result.scalar_one_or_none()
                
                if media_file and media_file.file_url:
                    # MediaFile의 file_url 사용 (일반적으로 /media/{user_id}/{filename} 형식)
                    if media_file.file_url.startswith("/"):
                        image_url = f"{media_base_url}{media_file.file_url}"
                    elif media_file.file_url.startswith("http://") or media_file.file_url.startswith("https://"):
                        image_url = media_file.file_url
                    else:
                        # 파일명만 있는 경우 creator_id 사용
                        image_url = f"{media_base_url}/media/{canvas.creator_id}/{media_file.file_url}"
                else:
                    # MediaFile이 없거나 file_url이 없는 경우, canvas.file_url과 creator_id 사용
                    image_url = f"{media_base_url}/media/{canvas.creator_id}/{file_url}"
            except Exception as media_error:
                logger.warning(f"⚠️ MediaFile 조회 실패, canvas.file_url 사용: {media_error}")
                # MediaFile 조회 실패 시 canvas.file_url과 creator_id 사용
                image_url = f"{media_base_url}/media/{canvas.creator_id}/{file_url}"
        
        logger.info(f"🖼️ 원본 이미지 다운로드 시작: {image_url} (file_url={file_url})")
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.get(image_url)
                response.raise_for_status()
                original_image_data = response.content
            except httpx.HTTPError as e:
                logger.error(f"❌ 이미지 다운로드 실패: {e}")
                raise HTTPException(status_code=500, detail=f"원본 이미지 다운로드 실패: {str(e)}")
        
        # 3. PIL Image로 변환
        try:
            original_image = Image.open(io.BytesIO(original_image_data))
            # RGBA 모드로 변환 (투명도 지원)
            if original_image.mode != 'RGBA':
                original_image = original_image.convert('RGBA')
        except Exception as e:
            logger.error(f"❌ 이미지 변환 실패: {e}")
            raise HTTPException(status_code=500, detail=f"이미지 변환 실패: {str(e)}")
        
        original_width, original_height = original_image.size
        logger.info(f"✅ 원본 이미지 로드 완료: {original_width}x{original_height}")
        
        # 4. 합성용 이미지 생성 (원본 이미지 복사)
        composite_image = original_image.copy()
        draw = ImageDraw.Draw(composite_image)
        
        # 5. 스케일 비율 계산 (프론트엔드 캔버스 크기 대비 원본 이미지 크기)
        scale_x = original_width / request.frontend_canvas_width
        scale_y = original_height / request.frontend_canvas_height
        
        logger.info(f"📏 스케일 비율: scale_x={scale_x:.2f}, scale_y={scale_y:.2f}")
        
        # 6. 선택한 레이어의 객체들만 조회
        selected_objects = []
        layers_used = 0
        objects_used = 0
        
        for layer_id in request.layer_ids:
            # 레이어 존재 확인
            layer_query = select(CanvasLayer).where(
                CanvasLayer.canvas_layer_id == layer_id,
                CanvasLayer.canvas_id == canvas_id
            )
            layer_result = await db.execute(layer_query)
            layer = layer_result.scalar_one_or_none()
            
            if not layer:
                logger.warning(f"⚠️ 레이어를 찾을 수 없음: layer_id={layer_id}")
                continue
            
            # 레이어의 객체들 조회 (말풍선은 제외)
            objects_query = select(CanvasLayerObject).where(
                CanvasLayerObject.canvas_layer_id == layer_id
            ).order_by(CanvasLayerObject.z_index)
            
            objects_result = await db.execute(objects_query)
            objects = objects_result.scalars().all()
            
            for obj in objects:
                selected_objects.append({
                    'object': obj,
                    'layer_id': layer_id
                })
                objects_used += 1
            
            if objects:
                layers_used += 1
        
        logger.info(f"✅ 선택된 객체: {objects_used}개 (레이어 {layers_used}개)")
        
        # 7. 객체들을 z_index 순으로 그리기
        for obj_data in selected_objects:
            obj = obj_data['object']
            obj_type = obj.object_type.upper()
            
            try:
                # 스타일 설정
                stroke_color = obj.stroke or "#000000"
                fill_color = obj.fill
                
                # 색상 파싱 (hex -> RGB)
                def hex_to_rgb(hex_color):
                    hex_color = hex_color.lstrip('#')
                    if len(hex_color) == 6:
                        return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
                    return (0, 0, 0)
                
                stroke_rgb = hex_to_rgb(stroke_color)
                fill_rgb = hex_to_rgb(fill_color) if fill_color else None
                
                if obj_type in ['PEN', 'LINE']:
                    # PEN/LINE: points 배열 사용
                    points = obj.points
                    if points:
                        if isinstance(points, str):
                            points = json.loads(points)
                        
                        if isinstance(points, list) and len(points) > 0:
                            # PIL ImageDraw는 좌표 튜플 리스트 필요: [(x1, y1), (x2, y2), ...]
                            pil_points = []
                            for point in points:
                                if isinstance(point, dict):
                                    x = (point.get('x', 0) or 0) * scale_x
                                    y = (point.get('y', 0) or 0) * scale_y
                                    pil_points.append((x, y))
                            
                            if len(pil_points) > 1:
                                draw.line(pil_points, fill=stroke_rgb, width=4)
                
                elif obj_type == 'RECTANGLE':
                    # RECTANGLE: x, y, width, height
                    x = (obj.x or 0) * scale_x
                    y = (obj.y or 0) * scale_y
                    width = (obj.width or 0) * scale_x
                    height = (obj.height or 0) * scale_y
                    
                    bbox = [x, y, x + width, y + height]
                    
                    if fill_rgb:
                        draw.rectangle(bbox, fill=fill_rgb, outline=stroke_rgb, width=4)
                    else:
                        draw.rectangle(bbox, outline=stroke_rgb, width=4)
                
                elif obj_type == 'CIRCLE':
                    # CIRCLE: x, y, radius
                    x = (obj.x or 0) * scale_x
                    y = (obj.y or 0) * scale_y
                    radius = (obj.radius or 0) * min(scale_x, scale_y)
                    
                    bbox = [x - radius, y - radius, x + radius, y + radius]
                    
                    if fill_rgb:
                        draw.ellipse(bbox, fill=fill_rgb, outline=stroke_rgb, width=4)
                    else:
                        draw.ellipse(bbox, outline=stroke_rgb, width=4)
                
            except Exception as obj_error:
                logger.warning(f"⚠️ 객체 그리기 실패: object_id={obj.canvas_layer_object_id}, error={obj_error}")
                continue
        
        # 8. 합성된 이미지를 Base64로 인코딩
        buffer = io.BytesIO()
        composite_image.save(buffer, format='PNG')
        image_bytes = buffer.getvalue()
        image_base64 = base64.b64encode(image_bytes).decode('utf-8')
        image_data_uri = f"data:image/png;base64,{image_base64}"
        
        logger.info(f"✅ 이미지 합성 완료: {original_width}x{original_height}, 레이어 {layers_used}개, 객체 {objects_used}개")
        
        return CompositeImageResponse(
            image_base64=image_data_uri,
            original_width=original_width,
            original_height=original_height,
            layers_used=layers_used,
            objects_used=objects_used
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 이미지 합성 실패: {e}")
        import traceback
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"이미지 합성 실패: {str(e)}")

