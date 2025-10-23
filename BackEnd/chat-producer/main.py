"""
채팅 서비스 - 웹소켓 기반 실시간 채팅
====================================

이 서비스는 실시간 채팅 기능을 제공합니다.

주요 기능:
1. 웹소켓 연결 관리
2. 실시간 메시지 전송/수신
3. 채팅방 관리
4. 사용자 상태 관리

포트: 8001
엔드포인트: /ws (웹소켓), /api/chat/* (REST API)
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from typing import List, Dict, Any
import json
import uvicorn
from datetime import datetime
import asyncio

# FastAPI 앱 생성
app = FastAPI(
    title="Chat Service",
    description="실시간 채팅 서비스 - 웹소켓 기반",
    version="1.0.0"
)

# CORS 설정 - 프론트엔드와 통신을 위해 필요
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",  # React 개발 서버
        "http://localhost:5173",  # Vite 개발 서버
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 연결 관리자 클래스
class ConnectionManager:
    """
    웹소켓 연결을 관리하는 클래스
    
    역할:
    1. 연결된 클라이언트 목록 관리
    2. 메시지 브로드캐스트
    3. 특정 사용자에게 메시지 전송
    """
    
    def __init__(self):
        # 활성 연결 목록: {websocket_id: {"websocket": websocket, "user_id": user_id, "room_id": room_id}}
        self.active_connections: Dict[str, Dict[str, Any]] = {}
        # 채팅방별 연결 목록: {room_id: [websocket_id1, websocket_id2, ...]}
        self.room_connections: Dict[str, List[str]] = {}
    
    async def connect(self, websocket: WebSocket, user_id: str, room_id: str = "general"):
        """
        새로운 웹소켓 연결을 수락하고 관리 목록에 추가
        
        Args:
            websocket: 웹소켓 연결 객체
            user_id: 사용자 ID
            room_id: 채팅방 ID (기본값: "general")
        """
        await websocket.accept()
        
        # 연결 ID 생성 (실제로는 더 복잡한 ID 생성 로직 사용)
        connection_id = f"{user_id}_{room_id}_{datetime.now().timestamp()}"
        
        # 연결 정보 저장
        self.active_connections[connection_id] = {
            "websocket": websocket,
            "user_id": user_id,
            "room_id": room_id,
            "connected_at": datetime.now()
        }
        
        # 채팅방별 연결 목록에 추가
        if room_id not in self.room_connections:
            self.room_connections[room_id] = []
        self.room_connections[room_id].append(connection_id)
        
        # 다른 사용자들에게 입장 알림
        await self.broadcast_to_room(room_id, {
            "type": "user_joined",
            "user_id": user_id,
            "message": f"{user_id}님이 입장했습니다.",
            "timestamp": datetime.now().isoformat()
        }, exclude_connection=connection_id)
        
        print(f"✅ 사용자 {user_id}가 채팅방 {room_id}에 연결되었습니다. (연결 ID: {connection_id})")
        return connection_id
    
    def disconnect(self, connection_id: str):
        """
        웹소켓 연결을 해제하고 관리 목록에서 제거
        
        Args:
            connection_id: 연결 ID
        """
        if connection_id in self.active_connections:
            connection_info = self.active_connections[connection_id]
            user_id = connection_info["user_id"]
            room_id = connection_info["room_id"]
            
            # 채팅방별 연결 목록에서 제거
            if room_id in self.room_connections:
                if connection_id in self.room_connections[room_id]:
                    self.room_connections[room_id].remove(connection_id)
            
            # 활성 연결 목록에서 제거
            del self.active_connections[connection_id]
            
            print(f"❌ 사용자 {user_id}가 채팅방 {room_id}에서 연결을 해제했습니다.")
    
    async def send_personal_message(self, connection_id: str, message: dict):
        """
        특정 연결에 메시지 전송
        
        Args:
            connection_id: 연결 ID
            message: 전송할 메시지 (딕셔너리)
        """
        if connection_id in self.active_connections:
            websocket = self.active_connections[connection_id]["websocket"]
            try:
                await websocket.send_text(json.dumps(message, ensure_ascii=False))
            except Exception as e:
                print(f"❌ 메시지 전송 실패: {e}")
    
    async def broadcast_to_room(self, room_id: str, message: dict, exclude_connection: str = None):
        """
        특정 채팅방의 모든 사용자에게 메시지 브로드캐스트
        
        Args:
            room_id: 채팅방 ID
            message: 전송할 메시지
            exclude_connection: 제외할 연결 ID (자신에게는 보내지 않음)
        """
        if room_id in self.room_connections:
            for connection_id in self.room_connections[room_id]:
                if exclude_connection and connection_id == exclude_connection:
                    continue
                await self.send_personal_message(connection_id, message)
    
    def get_room_users(self, room_id: str) -> List[str]:
        """
        특정 채팅방의 사용자 목록 반환
        
        Args:
            room_id: 채팅방 ID
            
        Returns:
            사용자 ID 목록
        """
        users = []
        if room_id in self.room_connections:
            for connection_id in self.room_connections[room_id]:
                if connection_id in self.active_connections:
                    users.append(self.active_connections[connection_id]["user_id"])
        return users
    
    def get_connection_count(self) -> int:
        """현재 활성 연결 수 반환"""
        return len(self.active_connections)
    
    def get_room_count(self) -> int:
        """현재 활성 채팅방 수 반환"""
        return len(self.room_connections)

# 연결 관리자 인스턴스 생성
manager = ConnectionManager()

@app.get("/")
async def root():
    """
    채팅 서비스 루트 엔드포인트
    서비스 상태 확인용
    """
    return {
        "service": "Chat Service",
        "status": "running",
        "port": 8001,
        "active_connections": manager.get_connection_count(),
        "active_rooms": manager.get_room_count()
    }

@app.get("/health")
async def health_check():
    """
    헬스 체크 엔드포인트
    서비스 상태와 연결 정보를 반환
    """
    return {
        "status": "healthy",
        "service": "chat",
        "active_connections": manager.get_connection_count(),
        "active_rooms": manager.get_room_count(),
        "rooms": list(manager.room_connections.keys())
    }

@app.get("/api/chat/rooms")
async def get_rooms():
    """
    활성 채팅방 목록 조회
    """
    rooms_info = {}
    for room_id, connections in manager.room_connections.items():
        rooms_info[room_id] = {
            "id": room_id,
            "user_count": len(connections),
            "users": manager.get_room_users(room_id)
        }
    
    return {
        "rooms": rooms_info,
        "total_rooms": len(rooms_info)
    }

@app.get("/api/chat/rooms/{room_id}/users")
async def get_room_users(room_id: str):
    """
    특정 채팅방의 사용자 목록 조회
    
    Args:
        room_id: 채팅방 ID
    """
    users = manager.get_room_users(room_id)
    return {
        "room_id": room_id,
        "users": users,
        "user_count": len(users)
    }

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, user_id: str = "anonymous", room_id: str = "general"):
    """
    웹소켓 연결 엔드포인트
    
    Args:
        websocket: 웹소켓 연결 객체
        user_id: 사용자 ID (쿼리 파라미터)
        room_id: 채팅방 ID (쿼리 파라미터, 기본값: "general")
    
    사용 예시:
    ws://localhost:8001/ws?user_id=user123&room_id=room1
    """
    connection_id = None
    
    try:
        # 연결 수락 및 관리자에 등록
        connection_id = await manager.connect(websocket, user_id, room_id)
        
        # 연결 성공 메시지 전송
        await manager.send_personal_message(connection_id, {
            "type": "connection_established",
            "message": "채팅 서버에 연결되었습니다.",
            "user_id": user_id,
            "room_id": room_id,
            "timestamp": datetime.now().isoformat()
        })
        
        # 현재 채팅방 사용자 목록 전송
        room_users = manager.get_room_users(room_id)
        await manager.send_personal_message(connection_id, {
            "type": "room_users",
            "room_id": room_id,
            "users": room_users,
            "timestamp": datetime.now().isoformat()
        })
        
        # 메시지 수신 루프
        while True:
            try:
                # 클라이언트로부터 메시지 수신
                data = await websocket.receive_text()
                message_data = json.loads(data)
                
                # 메시지 타입에 따른 처리
                message_type = message_data.get("type", "message")
                
                if message_type == "message":
                    # 일반 채팅 메시지
                    chat_message = {
                        "type": "message",
                        "user_id": user_id,
                        "room_id": room_id,
                        "content": message_data.get("content", ""),
                        "timestamp": datetime.now().isoformat()
                    }
                    
                    # 같은 채팅방의 모든 사용자에게 메시지 전송
                    await manager.broadcast_to_room(room_id, chat_message, exclude_connection=connection_id)
                    
                elif message_type == "ping":
                    # 연결 상태 확인
                    await manager.send_personal_message(connection_id, {
                        "type": "pong",
                        "timestamp": datetime.now().isoformat()
                    })
                
                print(f"📨 {user_id} → {room_id}: {message_data.get('content', '')}")
                
            except json.JSONDecodeError:
                # 잘못된 JSON 형식
                await manager.send_personal_message(connection_id, {
                    "type": "error",
                    "message": "잘못된 메시지 형식입니다.",
                    "timestamp": datetime.now().isoformat()
                })
                
    except WebSocketDisconnect:
        # 연결이 정상적으로 해제된 경우
        if connection_id:
            manager.disconnect(connection_id)
            # 다른 사용자들에게 퇴장 알림
            await manager.broadcast_to_room(room_id, {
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
            manager.disconnect(connection_id)

if __name__ == "__main__":
    """
    채팅 서비스 실행
    포트: 8001
    """
    print("🚀 채팅 서비스 시작 중...")
    print("📍 서비스 정보:")
    print("   - URL: http://localhost:8001")
    print("   - WebSocket: ws://localhost:8001/ws")
    print("   - API: http://localhost:8001/api/chat/*")
    print("\n🔗 테스트 URL:")
    print("   - http://localhost:8001/ (서비스 상태)")
    print("   - http://localhost:8001/health (헬스 체크)")
    print("   - http://localhost:8001/api/chat/rooms (채팅방 목록)")
    print("\n💬 웹소켓 연결 예시:")
    print("   ws://localhost:8001/ws?user_id=user123&room_id=general")
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8001,
        reload=True,
        log_level="info"
    )