"""
Socket.IO 서비스
===============

실시간 통신을 위한 Socket.IO 서비스
"""

import socketio
import asyncio
import logging
from typing import Dict, List, Optional
from datetime import datetime
from services.image_message_service import handle_image_message as process_image_message

logger = logging.getLogger(__name__)

# Socket.IO 서버 생성
sio = socketio.AsyncServer(
    cors_allowed_origins="*",  # 개발 환경에서만 사용
    logger=True,
    engineio_logger=True,
    async_mode='asgi'
)

class SocketIOService:
    """Socket.IO 서비스 클래스"""
    
    def __init__(self):
        self.connected_users: Dict[str, Dict] = {}  # sid -> user_info
        self.room_users: Dict[str, List[str]] = {}  # room -> [sid1, sid2, ...]
        
    async def on_connect(self, sid: str, environ: Dict):
        """클라이언트 연결 시"""
        logger.info(f"🔗 클라이언트 연결: {sid}")
        self.connected_users[sid] = {
            'connected_at': datetime.now(),
            'rooms': []
        }
        
    async def on_disconnect(self, sid: str):
        """클라이언트 연결 해제 시"""
        logger.info(f"❌ 클라이언트 연결 해제: {sid}")
        
        # 사용자가 속한 모든 방에서 제거
        if sid in self.connected_users:
            user_rooms = self.connected_users[sid].get('rooms', [])
            for room in user_rooms:
                await self.leave_room(sid, room)
            
            # 연결된 사용자 목록에서 제거
            del self.connected_users[sid]
    
    async def join_room(self, sid: str, room: str, user_info: Optional[Dict] = None):
        """방 입장"""
        try:
            await sio.enter_room(sid, room)
            
            # 사용자 정보 저장
            if sid in self.connected_users:
                if room not in self.connected_users[sid]['rooms']:
                    self.connected_users[sid]['rooms'].append(room)
                
                if user_info:
                    self.connected_users[sid].update(user_info)
            
            # 방별 사용자 목록 관리
            if room not in self.room_users:
                self.room_users[room] = []
            
            if sid not in self.room_users[room]:
                self.room_users[room].append(sid)
            
            logger.info(f"✅ 사용자 {sid}가 방 {room}에 입장")
            
            # 방의 다른 사용자들에게 입장 알림
            await sio.emit('user_joined', {
                'user_id': user_info.get('user_id') if user_info else None,
                'sid': sid,
                'timestamp': datetime.now().isoformat()
            }, room=room, skip_sid=sid)
            
            # 현재 방의 사용자 목록 전송
            await self.send_room_users(room)
            
        except Exception as e:
            logger.error(f"❌ 방 입장 실패: {e}")
    
    async def leave_room(self, sid: str, room: str):
        """방 퇴장"""
        try:
            await sio.leave_room(sid, room)
            
            # 사용자 정보에서 방 제거
            if sid in self.connected_users:
                if room in self.connected_users[sid]['rooms']:
                    self.connected_users[sid]['rooms'].remove(room)
            
            # 방별 사용자 목록에서 제거
            if room in self.room_users and sid in self.room_users[room]:
                self.room_users[room].remove(sid)
            
            logger.info(f"✅ 사용자 {sid}가 방 {room}에서 퇴장")
            
            # 방의 다른 사용자들에게 퇴장 알림
            await sio.emit('user_left', {
                'sid': sid,
                'timestamp': datetime.now().isoformat()
            }, room=room)
            
            # 현재 방의 사용자 목록 전송
            await self.send_room_users(room)
            
        except Exception as e:
            logger.error(f"❌ 방 퇴장 실패: {e}")
    
    async def send_message(self, room: str, message_data: Dict, skip_sid: Optional[str] = None):
        """메시지 전송"""
        try:
            await sio.emit('chat_message', message_data, room=room, skip_sid=skip_sid)
            logger.info(f"📤 메시지 전송: {room} - {message_data.get('content', '')[:50]}...")
        except Exception as e:
            logger.error(f"❌ 메시지 전송 실패: {e}")
    
    async def send_canvas_update(self, room: str, canvas_data: Dict, skip_sid: Optional[str] = None):
        """캔버스 업데이트 전송"""
        try:
            await sio.emit('canvas_update', canvas_data, room=room, skip_sid=skip_sid)
            logger.info(f"🎨 캔버스 업데이트 전송: {room}")
        except Exception as e:
            logger.error(f"❌ 캔버스 업데이트 전송 실패: {e}")
    
    async def send_room_users(self, room: str):
        """방의 사용자 목록 전송"""
        try:
            if room in self.room_users:
                user_list = []
                for sid in self.room_users[room]:
                    if sid in self.connected_users:
                        user_info = self.connected_users[sid].copy()
                        user_info['sid'] = sid
                        # datetime 객체를 문자열로 변환
                        if 'connected_at' in user_info:
                            user_info['connected_at'] = user_info['connected_at'].isoformat()
                        user_list.append(user_info)
                
                await sio.emit('room_users', {
                    'room': room,
                    'users': user_list,
                    'count': len(user_list)
                }, room=room)
                
        except Exception as e:
            logger.error(f"❌ 사용자 목록 전송 실패: {e}")
    
    def get_room_users(self, room: str) -> List[str]:
        """방의 사용자 목록 조회"""
        return self.room_users.get(room, [])
    
    def get_connected_users_count(self) -> int:
        """연결된 사용자 수 조회"""
        return len(self.connected_users)

# Socket.IO 이벤트 핸들러 등록
@sio.event
async def connect(sid, environ):
    """클라이언트 연결 이벤트"""
    await socketio_service.on_connect(sid, environ)

@sio.event
async def disconnect(sid):
    """클라이언트 연결 해제 이벤트"""
    await socketio_service.on_disconnect(sid)

@sio.event
async def join_room(sid, data):
    """방 입장 이벤트"""
    room = data.get('room')
    user_info = data.get('user_info', {})
    if room:
        await socketio_service.join_room(sid, room, user_info)

@sio.event
async def leave_room(sid, data):
    """방 퇴장 이벤트"""
    room = data.get('room')
    if room:
        await socketio_service.leave_room(sid, room)

@sio.event
async def send_message(sid, data):
    """메시지 전송 이벤트"""
    room = data.get('room')
    message_data = data.get('message_data', {})
    if room and message_data:
        # 메시지 타입 확인
        message_type = message_data.get('message_type', 'TEXT')
        
        if message_type == 'IMAGE':
            # 이미지 메시지 처리
            await handle_image_message(sid, room, message_data)
        else:
            # 텍스트 메시지 처리
            await socketio_service.send_message(room, message_data, skip_sid=sid)

@sio.event
async def canvas_draw(sid, data):
    """캔버스 그리기 이벤트"""
    room = data.get('room')
    canvas_data = data.get('canvas_data', {})
    if room and canvas_data:
        await socketio_service.send_canvas_update(room, canvas_data, skip_sid=sid)

async def handle_image_message(sid: str, room: str, message_data: Dict):
    """이미지 메시지 처리"""
    try:
        # 사용자 정보 가져오기
        user_info = socketio_service.connected_users.get(sid, {})
        user_id = user_info.get('user_id')
        
        if not user_id:
            logger.error(f"❌ 사용자 ID 없음: {sid}")
            return
        
        # 이미지 처리 중 알림
        await sio.emit('image_processing', {
            'message': '이미지 처리 중...',
            'timestamp': datetime.now().isoformat()
        }, room=room)
        
        # 이미지 메시지 데이터 구성
        image_data = {
            'user_id': user_id,
            'project_id': int(room),  # room은 project_id
            'content': message_data.get('content'),  # 이미지 URL 또는 Base64
            'message_type': 'IMAGE'
        }
        
        # 이미지 처리 (캔버스 생성, DB 저장)
        canvas_id = await process_image_message(image_data)
        
        if canvas_id:
            # 처리 완료된 이미지 메시지 전송
            final_message = {
                'content': message_data.get('content'),
                'user_id': user_id,
                'message_type': 'IMAGE',
                'canvas_id': canvas_id,
                'timestamp': datetime.now().isoformat()
            }
            
            await socketio_service.send_message(room, final_message, skip_sid=sid)
            logger.info(f"✅ 이미지 메시지 처리 완료: canvas_id={canvas_id}")
        else:
            # 처리 실패
            await sio.emit('image_error', {
                'message': '이미지 처리 실패',
                'timestamp': datetime.now().isoformat()
            }, room=sid)
            
    except Exception as e:
        logger.error(f"❌ 이미지 메시지 처리 실패: {e}")
        await sio.emit('image_error', {
            'message': f'이미지 처리 오류: {str(e)}',
            'timestamp': datetime.now().isoformat()
        }, room=sid)

# 전역 서비스 인스턴스
socketio_service = SocketIOService()
