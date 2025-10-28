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
import httpx

logger = logging.getLogger(__name__)

# 라우터 생성
router = APIRouter()

# 전역 WebSocket 서비스 인스턴스
websocket_service = WebSocketService()


async def handle_text_message_flow(user_id: int, project_id: int, content: str, connection_id: str):
    """
    텍스트 메시지 처리 플로우 (즉시 브로드캐스트 + 비동기 DB 저장)
    """
    try:
        # 1. 즉시 브로드캐스트 (사용자 경험 우선)
        chat_message = {
            "type": "message",
            "user_id": user_id,
            "room_id": str(project_id),
            "content": content,
            "message_type": "TEXT",
            "canvas_id": None,
            "timestamp": datetime.now().isoformat()
        }
        
        # 같은 채팅방의 모든 사용자에게 즉시 전송
        await websocket_service.broadcast_to_room(str(project_id), chat_message, exclude_connection=connection_id)
        
        # 2. 비동기로 DB 저장 (백그라운드 처리)
        import asyncio
        asyncio.create_task(save_text_message_to_db(user_id, project_id, content))
        
        # 3. Kafka로 메시지 전송 (선택적)
        try:
            kafka_service = get_kafka_service()
            kafka_service.send_chat_message(str(user_id), str(project_id), content)
        except Exception as e:
            print(f"❌ Kafka 메시지 전송 실패: {e}")
        
        print(f"📨 {user_id} → {project_id}: {content} (즉시 브로드캐스트)")
        
    except Exception as e:
        print(f"❌ 텍스트 메시지 처리 실패: {e}")


async def save_text_message_to_db(user_id: int, project_id: int, content: str):
    """
    텍스트 메시지를 DB에 비동기 저장
    """
    try:
        from chat.db.database import AsyncSessionLocal
        from chat.models.message import Message as MessageModel
        
        async with AsyncSessionLocal() as db:
            try:
                message = MessageModel(
                    project_id=project_id,
                    sender_id=user_id,
                    content=content,
                    message_type="TEXT",
                    canvas_id=None,
                    is_deleted=False,
                    is_updated=False
                )
                
                db.add(message)
                await db.commit()
                await db.refresh(message)
                
                logger.info(f"✅ 텍스트 메시지 DB 저장 완료: message_id={message.message_id}")
                
            except Exception as e:
                await db.rollback()
                logger.error(f"❌ 텍스트 메시지 DB 저장 실패: {e}")
                
    except Exception as e:
        logger.error(f"❌ 텍스트 메시지 DB 저장 중 오류: {e}")


async def handle_image_message_flow(user_id: int, project_id: int, image_data: dict, connection_id: str):
    """
    이미지 메시지 처리 플로우 (동기 처리)
    
    이미지 데이터를 받아서 동기적으로 처리하고 결과를 WebSocket으로 응답
    """
    try:
        # 로딩 메시지 전송
        await websocket_service.send_personal_message(connection_id, {
            "type": "image_processing",
            "message": "이미지 처리 중...",
            "timestamp": datetime.now().isoformat()
        })
        
        # 1. Messages 테이블에 임시 저장
        from chat.db.database import AsyncSessionLocal
        from chat.models.message import Message as MessageModel
        
        async with AsyncSessionLocal() as db:
            try:
                # 임시 메시지 저장
                message = MessageModel(
                    project_id=project_id,
                    sender_id=user_id,
                    content="",  # 임시로 빈 문자열
                    message_type="IMAGE",
                    canvas_id=None,  # 나중에 업데이트
                    is_deleted=False,
                    is_updated=False
                )
                
                db.add(message)
                await db.commit()
                await db.refresh(message)
                
                logger.info(f"✅ 임시 메시지 저장: message_id={message.message_id}")
                
                # 2. media-producer로 이미지 전송
                image_url = await process_image_with_media_producer(image_data, message.message_id, project_id, user_id)
                
                # 3. 캔버스 자동 생성
                message_data = {
                    "user_id": user_id,
                    "project_id": project_id,
                    "content": image_url,
                    "message_type": "IMAGE",
                    "message_id": message.message_id
                }
                
                canvas_id = await handle_image_message(message_data)
                
                # 4. Messages 테이블 업데이트
                message.content = image_url
                message.canvas_id = canvas_id
                await db.commit()
                
                # 5. 완료 메시지 구성
                chat_message = {
                    "type": "message",
                    "user_id": user_id,
                    "room_id": str(project_id),
                    "content": image_url,
                    "message_type": "IMAGE",
                    "canvas_id": canvas_id,
                    "message_id": message.message_id,
                    "timestamp": datetime.now().isoformat()
                }
                
                # 6. Kafka로 메시지 전송
                try:
                    kafka_service = get_kafka_service()
                    kafka_service.send_chat_message(str(user_id), str(project_id), image_url)
                except Exception as e:
                    print(f"❌ Kafka 이미지 메시지 전송 실패: {e}")
                
                # 7. 모든 사용자에게 브로드캐스트
                await websocket_service.broadcast_to_room(str(project_id), chat_message, exclude_connection=connection_id)
                
                print(f"🖼️ {user_id} → {project_id}: 이미지 처리 완료 (message_id: {message.message_id}, canvas_id: {canvas_id})")
                
            except Exception as e:
                await db.rollback()
                print(f"❌ 이미지 처리 실패: {e}")
                
                # 오류 메시지 전송
                error_message = {
                    "type": "error",
                    "message": f"이미지 처리 실패: {str(e)}",
                    "timestamp": datetime.now().isoformat()
                }
                await websocket_service.send_personal_message(connection_id, error_message)
                
    except Exception as e:
        print(f"❌ 이미지 메시지 처리 실패: {e}")
        
        # 오류 메시지 전송
        error_message = {
            "type": "error",
            "message": "이미지 업로드 중 오류가 발생했습니다.",
            "timestamp": datetime.now().isoformat()
        }
        await websocket_service.send_personal_message(connection_id, error_message)


async def process_image_with_media_producer(image_data: dict, message_id: int, project_id: int, user_id: int) -> str:
    """
    media-producer를 통해 이미지 처리
    """
    try:
        # Base64 이미지 데이터 처리
        if "base64" in image_data:
            import base64
            import io
            from PIL import Image
            
            # Base64 디코딩
            image_base64 = image_data["base64"].split(",")[1]  # data:image/png;base64, 제거
            image_bytes = base64.b64decode(image_base64)
            
            # 임시 파일 생성
            import tempfile
            import os
            
            file_extension = image_data.get("file_extension", "png")
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=f".{file_extension}")
            temp_file.write(image_bytes)
            temp_file.close()
            
            # media-producer로 전송
            async with httpx.AsyncClient() as client:
                with open(temp_file.name, "rb") as f:
                    response = await client.post(
                        "http://media-producer:8000/media/producer/message/",
                        files={"media_file": (f"image.{file_extension}", f, f"image/{file_extension}")},
                        data={
                            "project_id": project_id,
                            "message_id": message_id,
                            "uploader_id": user_id,
                            "tag": "chat_image"
                        }
                    )
                    
                    if response.status_code != 201:
                        raise Exception("media-producer 호출 실패")
            
            # 임시 파일 삭제
            os.unlink(temp_file.name)
            
            # 이미지 URL 생성 (실제로는 media-producer 응답에서 가져와야 함)
            image_url = f"https://dev.ssafy-playcon.co.kr/media/{user_id}/image_{message_id}.{file_extension}"
            
            return image_url
            
        else:
            raise Exception("지원하지 않는 이미지 형식")
            
    except Exception as e:
        logger.error(f"❌ media-producer 처리 실패: {e}")
        raise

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
                        # 이미지 메시지 처리 (이미지 데이터 객체 전달)
                        image_data = message_data.get("image_data", {})
                        await handle_image_message_flow(
                            user_id, project_id, image_data, connection_id
                        )
                    else:
                        # 텍스트 메시지 처리
                        await handle_text_message_flow(
                            user_id, project_id, content, connection_id
                        )
                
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
