"""
캔버스 WebSocket 라우터
======================

캔버스 실시간 피드백을 위한 WebSocket 엔드포인트입니다.
"""

from fastapi import WebSocket, WebSocketDisconnect, HTTPException, APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import sys
from pathlib import Path

# BackEnd 디렉토리를 Python path에 추가
project_root = Path(__file__).parent.parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from chat.db.database import get_db, AsyncSessionLocal
from chat.models.canvas import CanvasRoom, CanvasLayer, CanvasLayerObject
from services.websocket_service import WebSocketService
from schemas.chat_schemas import MessageType
import json
import logging
from datetime import datetime
from typing import Dict, Any

logger = logging.getLogger(__name__)

router = APIRouter()

# 전역 WebSocket 서비스 인스턴스
websocket_service = WebSocketService()


@router.websocket("/canvas/ws/{canvas_id}")
async def canvas_websocket_endpoint(
    websocket: WebSocket, 
    canvas_id: int,
    user_id: int = 1  # TODO: JWT 인증으로 변경
):
    """
    캔버스 WebSocket 연결 엔드포인트
    
    Args:
        websocket: 웹소켓 연결 객체
        canvas_id: 캔버스 ID
        user_id: 사용자 ID (쿼리 파라미터)
    
    사용 예시:
    ws://localhost:8001/canvas/ws/1?user_id=123
    """
    connection_id = None
    
    try:
        # 연결 수락 및 관리자에 등록
        connection_id = await websocket_service.connect(websocket, user_id, canvas_id)
        
        # 캔버스 정보 조회
        async with AsyncSessionLocal() as db:
            canvas_query = select(CanvasRoom).where(CanvasRoom.canvas_id == canvas_id)
            canvas_result = await db.execute(canvas_query)
            canvas = canvas_result.scalar_one_or_none()
            
            if not canvas:
                await websocket.close(code=1008, reason="캔버스를 찾을 수 없습니다")
                return
            
            # 레이어 존재 확인 및 생성
            layer_query = select(CanvasLayer).where(
                CanvasLayer.canvas_id == canvas_id,
                CanvasLayer.user_id == user_id
            )
            layer_result = await db.execute(layer_query)
            layer = layer_result.scalar_one_or_none()
            
            if not layer:
                # 레이어 자동 생성
                layer = CanvasLayer(
                    canvas_id=canvas_id,
                    user_id=user_id,
                    layer_name=f"User {user_id}"
                )
                db.add(layer)
                await db.commit()
                await db.refresh(layer)
        
        # 연결 성공 메시지
        await websocket_service.send_personal_message(connection_id, {
            "type": "connection_established",
            "message": "캔버스에 연결되었습니다.",
            "canvas_id": canvas_id,
            "user_id": user_id,
            "layer_id": layer.canvas_layer_id,
            "timestamp": datetime.now().isoformat()
        })
        
        # 다른 사용자들에게 입장 알림
        await websocket_service.broadcast_to_room(str(canvas_id), {
            "type": "user_joined_canvas",
            "user_id": user_id,
            "canvas_id": canvas_id,
            "message": f"사용자 {user_id}가 캔버스에 참여했습니다.",
            "timestamp": datetime.now().isoformat()
        }, exclude_connection=connection_id)
        
        # 메시지 수신 루프
        while True:
            try:
                # 클라이언트로부터 메시지 수신
                data = await websocket.receive_text()
                message_data = json.loads(data)
                
                event_type = message_data.get("type")
                
                if event_type == "create_object":
                    # 객체 생성
                    await handle_create_object(
                        connection_id, 
                        canvas_id, 
                        user_id, 
                        layer.canvas_layer_id, 
                        message_data,
                        exclude_connection=connection_id
                    )
                
                elif event_type == "update_object":
                    # 객체 수정
                    await handle_update_object(
                        connection_id,
                        canvas_id,
                        message_data,
                        exclude_connection=connection_id
                    )
                
                elif event_type == "delete_object":
                    # 객체 삭제
                    await handle_delete_object(
                        connection_id,
                        canvas_id,
                        message_data,
                        exclude_connection=connection_id
                    )
                
                elif event_type == "toggle_layer":
                    # 레이어 토글
                    await handle_toggle_layer(
                        connection_id,
                        canvas_id,
                        user_id,
                        message_data,
                        exclude_connection=connection_id
                    )
                
                elif event_type == "ping":
                    # 연결 상태 확인
                    await websocket_service.send_personal_message(connection_id, {
                        "type": "pong",
                        "timestamp": datetime.now().isoformat()
                    })
                
            except json.JSONDecodeError:
                await websocket_service.send_personal_message(connection_id, {
                    "type": "error",
                    "message": "잘못된 메시지 형식입니다.",
                    "timestamp": datetime.now().isoformat()
                })
            except Exception as e:
                logger.error(f"❌ 메시지 처리 중 오류: {e}")
                break
                
    except WebSocketDisconnect:
        if connection_id:
            websocket_service.disconnect(connection_id)
            
            # 다른 사용자들에게 퇴장 알림
            await websocket_service.broadcast_to_room(str(canvas_id), {
                "type": "user_left_canvas",
                "user_id": user_id,
                "canvas_id": canvas_id,
                "message": f"사용자 {user_id}가 캔버스를 떠났습니다.",
                "timestamp": datetime.now().isoformat()
            })
        logger.info(f"🔌 사용자 {user_id}가 캔버스 {canvas_id}에서 연결을 해제했습니다.")
        
    except Exception as e:
        logger.error(f"❌ 캔버스 WebSocket 오류: {e}")
        if connection_id:
            websocket_service.disconnect(connection_id)


async def handle_create_object(
    connection_id: str,
    canvas_id: int,
    user_id: int,
    layer_id: int,
    message_data: Dict[str, Any],
    exclude_connection: str = None
):
    """객체 생성 처리"""
    try:
        # Kafka로 이벤트 전송
        from services.kafka_service import get_kafka_service
        kafka_service = get_kafka_service()
        
        kafka_service.send_canvas_event(
            event_type="canvas_object_created",
            canvas_id=str(canvas_id),
            data={
                "layer_id": layer_id,
                "user_id": user_id,
                "object_data": message_data.get("object_data")
            }
        )
        
        # 다른 사용자들에게 브로드캐스트
        await websocket_service.broadcast_to_room(str(canvas_id), {
            "type": "object_created",
            "canvas_id": canvas_id,
            "layer_id": layer_id,
            "user_id": user_id,
            "object_data": message_data.get("object_data"),
            "timestamp": datetime.now().isoformat()
        }, exclude_connection=exclude_connection)
        
    except Exception as e:
        logger.error(f"❌ 객체 생성 처리 실패: {e}")


async def handle_update_object(
    connection_id: str,
    canvas_id: int,
    message_data: Dict[str, Any],
    exclude_connection: str = None
):
    """객체 수정 처리"""
    try:
        # Kafka로 이벤트 전송
        from services.kafka_service import get_kafka_service
        kafka_service = get_kafka_service()
        
        kafka_service.send_canvas_event(
            event_type="canvas_object_updated",
            canvas_id=str(canvas_id),
            data={
                "object_id": message_data.get("object_id"),
                "object_data": message_data.get("object_data")
            }
        )
        
        await websocket_service.broadcast_to_room(str(canvas_id), {
            "type": "object_updated",
            "canvas_id": canvas_id,
            "object_id": message_data.get("object_id"),
            "object_data": message_data.get("object_data"),
            "timestamp": datetime.now().isoformat()
        }, exclude_connection=exclude_connection)
        
    except Exception as e:
        logger.error(f"❌ 객체 수정 처리 실패: {e}")


async def handle_delete_object(
    connection_id: str,
    canvas_id: int,
    message_data: Dict[str, Any],
    exclude_connection: str = None
):
    """객체 삭제 처리"""
    try:
        # Kafka로 이벤트 전송
        from services.kafka_service import get_kafka_service
        kafka_service = get_kafka_service()
        
        kafka_service.send_canvas_event(
            event_type="canvas_object_deleted",
            canvas_id=str(canvas_id),
            data={
                "object_id": message_data.get("object_id")
            }
        )
        
        await websocket_service.broadcast_to_room(str(canvas_id), {
            "type": "object_deleted",
            "canvas_id": canvas_id,
            "object_id": message_data.get("object_id"),
            "timestamp": datetime.now().isoformat()
        }, exclude_connection=exclude_connection)
        
    except Exception as e:
        logger.error(f"❌ 객체 삭제 처리 실패: {e}")


async def handle_toggle_layer(
    connection_id: str,
    canvas_id: int,
    user_id: int,
    message_data: Dict[str, Any],
    exclude_connection: str = None
):
    """레이어 토글 처리"""
    try:
        # Kafka로 이벤트 전송
        from services.kafka_service import get_kafka_service
        kafka_service = get_kafka_service()
        
        kafka_service.send_canvas_event(
            event_type="canvas_layer_toggled",
            canvas_id=str(canvas_id),
            data={
                "layer_id": message_data.get("layer_id"),
                "user_id": user_id,
                "is_visible": message_data.get("is_visible")
            }
        )
        
        await websocket_service.broadcast_to_room(str(canvas_id), {
            "type": "layer_toggled",
            "canvas_id": canvas_id,
            "layer_id": message_data.get("layer_id"),
            "user_id": user_id,
            "is_visible": message_data.get("is_visible"),
            "timestamp": datetime.now().isoformat()
        }, exclude_connection=exclude_connection)
        
    except Exception as e:
        logger.error(f"❌ 레이어 토글 처리 실패: {e}")

