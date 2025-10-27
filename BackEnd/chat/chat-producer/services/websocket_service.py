"""
WebSocket 서비스
===============

WebSocket 연결과 메시지 처리를 담당하는 서비스입니다.
"""

from fastapi import WebSocket, HTTPException
from typing import Dict, List, Any
import json
import uuid
import logging
from datetime import datetime
from schemas.chat_schemas import WebSocketMessage, RoomInfo, ConnectionInfo

# 로거 설정
logger = logging.getLogger(__name__)

class WebSocketService:
    """
    WebSocket 연결과 메시지 처리를 담당하는 클래스
    
    주요 기능:
    - WebSocket 연결 관리
    - 사용자별 연결 추적
    - 메시지 브로드캐스트
    - 연결 통계 관리
    """
    
    def __init__(self):
        # 활성 연결 목록: {connection_id: {"websocket": websocket, "user_id": user_id, "room_id": room_id}}
        self.active_connections: Dict[str, Dict[str, Any]] = {}
        # 채팅방별 연결 목록: {room_id: [connection_id1, connection_id2, ...]}
        self.room_connections: Dict[str, List[str]] = {}
        # 채팅방당 최대 인원 수
        self.max_users_per_room = 10
    
    async def connect(self, websocket: WebSocket, user_id: int, project_id: int = 1) -> str:
        """
        새로운 웹소켓 연결을 수락하고 관리 목록에 추가
        
        Args:
            websocket: 웹소켓 연결 객체
            user_id: 사용자 ID
            project_id: 프로젝트 ID (기본값: 1)
            
        Returns:
            str: 연결 ID
            
        Raises:
            HTTPException: 연결 실패 시
        """
        try:
            # 프로젝트 인원 수 확인
            current_users = len(self.room_connections.get(str(project_id), []))
            if current_users >= self.max_users_per_room:
                await websocket.close(code=1008, reason="프로젝트가 가득참")
                raise HTTPException(status_code=400, detail="프로젝트가 가득참 (최대 10명)")
            
            # 웹소켓 연결 수락
            await websocket.accept()
            
            # 연결 ID 생성
            connection_id = str(uuid.uuid4())
            
            # 연결 정보 저장
            self.active_connections[connection_id] = {
                "websocket": websocket,
                "user_id": user_id,
                "room_id": str(project_id)
            }
            
            # 채팅방별 연결 목록에 추가
            if str(project_id) not in self.room_connections:
                self.room_connections[str(project_id)] = []
            self.room_connections[str(project_id)].append(connection_id)
            
            logger.info(f"✅ 사용자 {user_id}가 채팅방 {project_id}에 연결되었습니다. (연결 ID: {connection_id})")
            
            return connection_id
            
        except Exception as e:
            logger.error(f"❌ 웹소켓 연결 실패: {e}")
            raise HTTPException(status_code=500, detail=f"연결 실패: {str(e)}")
    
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
            
            logger.info(f"❌ 사용자 {user_id}가 채팅방 {room_id}에서 연결을 해제했습니다.")
    
    async def send_personal_message(self, connection_id: str, message: dict):
        """
        특정 연결에 메시지 전송
        
        Args:
            connection_id: 연결 ID
            message: 전송할 메시지
        """
        if connection_id in self.active_connections:
            websocket = self.active_connections[connection_id]["websocket"]
            try:
                await websocket.send_text(json.dumps(message, ensure_ascii=False))
            except Exception as e:
                print(f"❌ 메시지 전송 실패: {e}")
                pass
    
    async def broadcast_to_room(self, room_id: str, message: dict, exclude_connection: str = None):
        """
        특정 채팅방의 모든 사용자에게 메시지 브로드캐스트
        
        Args:
            room_id: 채팅방 ID
            message: 전송할 메시지
            exclude_connection: 제외할 연결 ID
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
            List[str]: 사용자 ID 목록
        """
        if room_id not in self.room_connections:
            return []
        
        user_ids = []
        for connection_id in self.room_connections[room_id]:
            if connection_id in self.active_connections:
                user_id = self.active_connections[connection_id]["user_id"]
                user_ids.append(str(user_id))
        
        return user_ids
    
    def get_connection_count(self) -> int:
        """현재 활성 연결 수 반환"""
        return len(self.active_connections)
    
    def get_room_count(self) -> int:
        """현재 활성 채팅방 수 반환"""
        return len(self.room_connections)
    
    def get_health_status(self):
        """헬스 체크 상태 반환"""
        return {
            "status": "healthy",
            "active_connections": self.get_connection_count(),
            "active_rooms": self.get_room_count(),
            "rooms": list(self.room_connections.keys())
        }
    
    def get_projects(self):
        """프로젝트 목록 반환"""
        projects = []
        for project_id, connections in self.room_connections.items():
            projects.append({
                "project_id": project_id,
                "user_count": len(connections),
                "max_users": self.max_users_per_room
            })
        return {"projects": projects}
    
    def get_project_users(self, project_id: str) -> List[str]:
        """
        특정 프로젝트의 사용자 목록 반환
        
        Args:
            project_id: 프로젝트 ID
            
        Returns:
            List[str]: 사용자 ID 목록
        """
        if project_id not in self.room_connections:
            return []
        
        user_ids = []
        for connection_id in self.room_connections[project_id]:
            if connection_id in self.active_connections:
                user_id = self.active_connections[connection_id]["user_id"]
                user_ids.append(str(user_id))
        
        return user_ids
