"""
WebSocket 관련 라우터
====================

WebSocket 연결과 관련된 엔드포인트를 정의합니다.
"""

from fastapi import WebSocket, WebSocketDisconnect, HTTPException, APIRouter
from ..services.connection_service import ConnectionService
from ..services.kafka_service import get_kafka_service
from ..schemas.chat_schemas import WebSocketMessage
from ..schemas.user_schemas import KafkaUserEvent
import json
from datetime import datetime

# 라우터 생성
router = APIRouter()

# 전역 ConnectionService 인스턴스
connection_service = ConnectionService()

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
        connection_id = await connection_service.connect(websocket, user_id, project_id)
        
        # 연결 성공 메시지 전송
        await connection_service.send_personal_message(connection_id, {
            "type": "connection_established",
            "message": "채팅 서버에 연결되었습니다.",
            "user_id": user_id,
            "project_id": project_id,
            "timestamp": datetime.now().isoformat()
        })
        
        # 다른 사용자들에게 입장 알림
        await connection_service.broadcast_to_room(str(project_id), {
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
                
                if message_type == "message" and content.strip():
                    # 채팅 메시지 처리
                    chat_message = {
                        "type": "message",
                        "user_id": user_id,
                        "room_id": str(project_id),
                        "content": content,
                        "timestamp": datetime.now().isoformat()
                    }
                    
                    # Kafka로 메시지 전송
                    try:
                        kafka_service = get_kafka_service()
                        kafka_service.send_chat_message(str(user_id), str(project_id), content)
                    except Exception as e:
                        # logger.error(f"❌ Kafka 메시지 전송 실패: {e}")
                        pass
                    
                    # 같은 채팅방의 모든 사용자에게 메시지 전송
                    await connection_service.broadcast_to_room(str(project_id), chat_message, exclude_connection=connection_id)
                    
                    # logger.info(f"📨 {user_id} → {project_id}: {content}")
                    
                elif message_type == "ping":
                    # 연결 상태 확인
                    await connection_service.send_personal_message(connection_id, {
                        "type": "pong",
                        "timestamp": datetime.now().isoformat()
                    })
                
                # print(f"📨 {user_id} → {project_id}: {message_data.get('content', '')}")
                
            except json.JSONDecodeError:
                # 잘못된 JSON 형식
                await connection_service.send_personal_message(connection_id, {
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
            connection_service.disconnect(connection_id)
            
            # 다른 사용자들에게 퇴장 알림
            await connection_service.broadcast_to_room(str(project_id), {
                "type": "user_left",
                "user_id": user_id,
                "message": f"{user_id}님이 퇴장했습니다.",
                "timestamp": datetime.now().isoformat()
            })
        # print(f"🔌 사용자 {user_id}가 연결을 해제했습니다.")
        
    except Exception as e:
        # 예상치 못한 오류
        # print(f"❌ 웹소켓 오류: {e}")
        if connection_id:
            connection_service.disconnect(connection_id)
