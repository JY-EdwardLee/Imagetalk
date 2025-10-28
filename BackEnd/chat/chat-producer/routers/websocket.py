"""
WebSocket 관련 라우터
====================

WebSocket 연결과 관련된 엔드포인트를 정의합니다.
"""

from fastapi import WebSocket, WebSocketDisconnect, HTTPException, APIRouter
from services.websocket_service import WebSocketService
from services.kafka_service import get_kafka_service
from services.image_message_service import handle_image_message
from schemas.chat_schemas import WebSocketMessage
from schemas.user_schemas import KafkaUserEvent
import json
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

# 라우터 생성
router = APIRouter()

# 전역 WebSocket 서비스 인스턴스
websocket_service = WebSocketService()


async def handle_text_message_flow(user_id: int, project_id: int, content: str, connection_id: str):
    """
    텍스트 메시지 처리 플로우
    """
    # 채팅 메시지 처리
    chat_message = {
        "type": "message",
        "user_id": user_id,
        "room_id": str(project_id),
        "content": content,
        "message_type": "TEXT",
        "canvas_id": None,
        "timestamp": datetime.now().isoformat()
    }
    
    # Kafka로 메시지 전송
    try:
        kafka_service = get_kafka_service()
        kafka_service.send_chat_message(str(user_id), str(project_id), content)
    except Exception as e:
        print(f"❌ Kafka 메시지 전송 실패: {e}")
    
    # 같은 채팅방의 모든 사용자에게 메시지 전송
    await websocket_service.broadcast_to_room(str(project_id), chat_message, exclude_connection=connection_id)
    
    print(f"📨 {user_id} → {project_id}: {content}")


async def handle_image_message_flow(user_id: int, project_id: int, image_url: str, connection_id: str):
    """
    이미지 메시지 처리 플로우 (수정된 버전)
    
    이미지는 이미 media-producer에서 처리되어 URL이 생성된 상태
    Messages 테이블에 먼저 저장하고 실제 message_id를 사용
    """
    try:
        # 1. Messages 테이블에 먼저 저장
        from chat.db.database import AsyncSessionLocal
        from chat.models.message import Message as MessageModel
        
        async with AsyncSessionLocal() as db:
            try:
                # Messages 테이블에 저장
                message = MessageModel(
                    project_id=project_id,
                    sender_id=user_id,
                    content=image_url,
                    message_type="IMAGE",
                    canvas_id=None,  # 나중에 업데이트
                    is_deleted=False,
                    is_updated=False
                )
                
                db.add(message)
                await db.commit()
                await db.refresh(message)
                
                logger.info(f"✅ Messages 테이블에 이미지 메시지 저장: message_id={message.message_id}")
                
                # 2. 이미지 메시지 데이터 구성
                message_data = {
                    "user_id": user_id,
                    "project_id": project_id,
                    "content": image_url,
                    "message_type": "IMAGE",
                    "message_id": message.message_id  # 실제 DB ID 사용
                }
                
                # 3. 자동 캔버스 생성 (MediaFile, CanvasRoom, CanvasLayer 생성)
                canvas_id = await handle_image_message(message_data)
                
                # 4. Messages 테이블 업데이트 (canvas_id)
                message.canvas_id = canvas_id
                await db.commit()
                
                # 5. 채팅 메시지 구성 (canvas_id 포함)
                chat_message = {
                    "type": "message",
                    "user_id": user_id,
                    "room_id": str(project_id),
                    "content": image_url,
                    "message_type": "IMAGE",
                    "canvas_id": canvas_id,
                    "message_id": message.message_id,  # 실제 DB ID
                    "timestamp": datetime.now().isoformat()
                }
                
                # 6. Kafka로 메시지 전송 (canvas_id 포함된 완전한 데이터)
                try:
                    kafka_service = get_kafka_service()
                    # 이미지 메시지도 일반 채팅 메시지로 전송
                    kafka_service.send_chat_message(str(user_id), str(project_id), image_url)
                except Exception as e:
                    print(f"❌ Kafka 이미지 메시지 전송 실패: {e}")
                
                # 7. 같은 채팅방의 모든 사용자에게 메시지 전송
                await websocket_service.broadcast_to_room(str(project_id), chat_message, exclude_connection=connection_id)
                
                print(f"🖼️ {user_id} → {project_id}: 이미지 업로드 (message_id: {message.message_id}, canvas_id: {canvas_id})")
                
            except Exception as e:
                await db.rollback()
                print(f"❌ DB 저장 실패: {e}")
                raise
                
    except Exception as e:
        print(f"❌ 이미지 메시지 처리 실패: {e}")
        
        # 오류 메시지 전송
        error_message = {
            "type": "error",
            "message": "이미지 업로드 중 오류가 발생했습니다.",
            "timestamp": datetime.now().isoformat()
        }
        await websocket_service.send_personal_message(connection_id, error_message)

@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, user_id: int = 1, project_id: int = 1):
    """
    웹소켓 연결 엔드포인트 (프로젝트 기반)
    
    Args:
        websocket: 웹소켓 연결 객체
        user_id: 사용자 ID (쿼리 파라미터)
        project_id: 프로젝트 ID (쿼리 파라미터, 기본값: 1)
    
    사용 예시:
    ws://localhost:8001/ws?user_id=123&project_id=456
    """
    connection_id = None
    
    try:
        # 연결 수락 및 관리자에 등록
        connection_id = await websocket_service.connect(websocket, user_id, project_id)
        
        # 연결 성공 메시지 전송
        await websocket_service.send_personal_message(connection_id, {
            "type": "connection_established",
            "message": "채팅 서버에 연결되었습니다.",
            "user_id": user_id,
            "project_id": project_id,
            "timestamp": datetime.now().isoformat()
        })
        
        # 다른 사용자들에게 입장 알림
        await websocket_service.broadcast_to_room(str(project_id), {
            "type": "user_joined",
            "user_id": user_id,
            "message": f"사용자 {user_id}가 입장했습니다.",
            "timestamp": datetime.now().isoformat()
        }, exclude_connection=connection_id)
        
        # Kafka로 사용자 입장 이벤트 전송
        try:
            kafka_service = get_kafka_service()
            kafka_service.send_user_event(
                "user_joined",
                str(user_id),
                str(project_id),
                f"사용자 {user_id}가 프로젝트 {project_id}에 입장했습니다"
            )
        except Exception as e:
            # logger.error(f"❌ Kafka 이벤트 전송 실패: {e}")
            pass
        
        # 메시지 수신 루프
        while True:
            try:
                # 클라이언트로부터 메시지 수신
                data = await websocket.receive_text()
                message_data = json.loads(data)
                
                message_type = message_data.get("type", "message")
                content = message_data.get("content", "")
                media_type = message_data.get("message_type", "TEXT")  # TEXT, IMAGE, NOTICE
                
                if message_type == "message" and content.strip():
                    # 메시지 타입에 따른 처리
                    if media_type == "IMAGE":
                        # 이미지 메시지 처리
                        await handle_image_message_flow(
                            user_id, project_id, content, connection_id
                        )
                    else:
                        # 텍스트 메시지 처리
                        await handle_text_message_flow(
                            user_id, project_id, content, connection_id
                        )
                    
                elif message_type == "ping":
                    # 연결 상태 확인
                    await websocket_service.send_personal_message(connection_id, {
                        "type": "pong",
                        "timestamp": datetime.now().isoformat()
                    })
                
                print(f"📨 {user_id} → {project_id}: {message_data.get('content', '')}")
                
            except json.JSONDecodeError:
                # 잘못된 JSON 형식
                await websocket_service.send_personal_message(connection_id, {
                    "type": "error",
                    "message": "잘못된 메시지 형식입니다.",
                    "timestamp": datetime.now().isoformat()
                })
            except Exception as e:
                # logger.error(f"❌ 메시지 처리 중 오류: {e}")
                break
                
    except WebSocketDisconnect:
        # 정상적인 연결 해제
        if connection_id:
            websocket_service.disconnect(connection_id)
            
            # 다른 사용자들에게 퇴장 알림
            await websocket_service.broadcast_to_room(str(project_id), {
                "type": "user_left",
                "user_id": user_id,
                "message": f"{user_id}님이 퇴장했습니다.",
                "timestamp": datetime.now().isoformat()
            })
        print(f"🔌 사용자 {user_id}가 연결을 해제했습니다.")
        
    except Exception as e:
        # 예상치 못한 오류
        print(f"❌ 웹소켓 오류: {e}")
        if connection_id:
            websocket_service.disconnect(connection_id)
