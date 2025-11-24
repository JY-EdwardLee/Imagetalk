"""
Socket.IO 서비스
===============

실시간 통신을 위한 Socket.IO 서비스
"""

import socketio
import asyncio
import logging
from typing import Dict, List, Optional
from datetime import datetime, timezone
from services.kafka_service import get_kafka_service
from services.media_upload_service import upload_to_media_producer, update_to_media_producer
from db.database import AsyncSessionLocal
from models.message import Message, MessageType
from models.user import User
from models.canvas import MediaFile, CanvasRoom, CanvasLayer
from models.project import ProjectMember
from sqlalchemy import insert, select, update
import sys
from pathlib import Path
from services.classification import classification

# JWT 토큰 검증 함수 (MSA: 독립적인 구현)
# MSA 구조: 각 서비스는 독립적으로 JWT 토큰을 검증합니다.
# - auth_service와 동일한 SECRET_KEY와 ALGORITHM을 환경변수로 공유
# - 서비스 간 직접 import 없이 독립적으로 동작
import jwt
import os
from dotenv import load_dotenv

# logger는 먼저 정의 (verify_token에서 사용)
logger = logging.getLogger(__name__)

# 환경변수 로드
env_path = Path(__file__).parent.parent / ".env"
if env_path.exists():
    load_dotenv(env_path)

# JWT 설정 (auth_service와 동일한 환경변수 사용)
# MSA: 각 서비스는 독립적으로 환경변수에서 SECRET_KEY를 읽음
SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = os.getenv("ALGORITHM", "HS256")

def verify_token(token: str):
    """
    JWT 토큰 검증 (MSA: 독립적인 구현)
    
    auth_service와 동일한 검증 로직이지만, 각 서비스에서 독립적으로 구현합니다.
    공통점: SECRET_KEY와 ALGORITHM을 환경변수로 공유
    
    Args:
        token: JWT 토큰 문자열
        
    Returns:
        dict: 토큰에 포함된 데이터 (user_id, exp 등)
        None: 토큰이 유효하지 않거나 만료된 경우
    """
    logger.info(f"🔐 Socket.IO JWT 토큰 검증 시작 (토큰 길이: {len(token) if token else 0})")
    
    if not SECRET_KEY:
        logger.error("❌ SECRET_KEY가 설정되지 않았습니다. JWT 검증이 실패할 수 있습니다.")
        return None
    
    logger.debug(f"🔑 SECRET_KEY 존재: {bool(SECRET_KEY)}, ALGORITHM: {ALGORITHM}")
    
    try:
        # 토큰 디코딩
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )
        
        logger.info(f"✅ Socket.IO JWT 토큰 디코딩 성공: user_id={payload.get('user_id')}, type={payload.get('type')}, exp={payload.get('exp')}")
        
        # 토큰 타입 확인
        if payload.get("type") != "access":
            logger.warning(f"⚠️ 토큰 타입 불일치: {payload.get('type')} (기대값: access)")
            return None
        
        logger.info(f"✅ Socket.IO JWT 토큰 검증 완료: user_id={payload.get('user_id')}")
        return payload
        
    except jwt.ExpiredSignatureError:
        logger.warning("⚠️ Socket.IO JWT 토큰 만료됨")
        return None
    except jwt.InvalidTokenError as e:
        logger.warning(f"⚠️ Socket.IO 유효하지 않은 JWT 토큰: {e}")
        return None
    except Exception as e:
        logger.error(f"❌ Socket.IO JWT 토큰 검증 오류: {e}")
        return None

# Socket.IO 서버 생성 (Redis 사용 안 함)
# Socket.IO는 기본적으로 Redis를 사용하려고 하는데,
# Python 3.11과 aioredis 호환성 문제로 client_manager를 None으로 설정
sio = socketio.AsyncServer(
    cors_allowed_origins="*",
    logger=False,  # 배포 환경에서는 로그 비활성화
    engineio_logger=False,  # 배포 환경에서는 로그 비활성화
    async_mode='asgi',
    client_manager=None,  # Redis 사용 안 함
    max_http_buffer_size=1024 * 1024 * 10  # 10MB
)

class SocketIOService:
    """Socket.IO 서비스 클래스"""
    
    def __init__(self):
        self.connected_users: Dict[str, Dict] = {}  # sid -> user_info
        self.room_users: Dict[str, List[str]] = {}  # room -> [sid1, sid2, ...]
        
    async def on_connect(self, sid: str, environ: Dict) -> bool:
        """
        클라이언트 연결 시 (JWT 검증 포함)
        
        Returns:
            bool: True면 연결 허용, False면 연결 거부
        """
        logger.info(f"🔗 클라이언트 연결 시도: {sid}")
        
        # JWT 토큰 검증
        token = None
        user_id = None
        project_id = None
        
        # 1. 쿠키에서 토큰 추출 (우선순위 1: 프론트엔드에서 쿠키로 저장)
        cookie_header = environ.get('HTTP_COOKIE', '')
        if cookie_header:
            import http.cookies
            try:
                cookies = http.cookies.SimpleCookie(cookie_header)
                # access_token 쿠키에서 토큰 읽기
                if 'access_token' in cookies:
                    token = cookies['access_token'].value
                    logger.info(f"🍪 쿠키에서 토큰 추출 성공: sid={sid}, 토큰 길이: {len(token)}")
            except Exception as e:
                logger.warning(f"⚠️ 쿠키 파싱 실패: {e}")
        
        # 2. Authorization 헤더에서 토큰 추출 (Socket.IO는 헤더를 HTTP_* 형식으로 전달)
        # 예: Authorization 헤더 → HTTP_AUTHORIZATION
        if not token:
            auth_header = environ.get('HTTP_AUTHORIZATION') or environ.get('HTTP_AUTHORIZATION_BEARER')
            if auth_header and auth_header.startswith('Bearer '):
                token = auth_header.split(' ')[1]
                logger.info(f"🔐 Authorization 헤더에서 토큰 추출: sid={sid}, 토큰 길이: {len(token)}")
        
        # 3. query string에서 토큰 추출 (token 또는 access_token) - 최후의 수단
        if not token:
            query_string = environ.get('QUERY_STRING', '')
            if query_string:
                import urllib.parse
                params = urllib.parse.parse_qs(query_string)
                token = params.get('token', [None])[0] or params.get('access_token', [None])[0]
                project_id = params.get('project_id', [None])[0]
                
                if token:
                    logger.info(f"🔗 Query string에서 토큰 추출: sid={sid}, 토큰 길이: {len(token)}")
                
                if project_id:
                    try:
                        project_id = int(project_id)
                    except (ValueError, TypeError):
                        project_id = None
        
        # 4. JWT 토큰 검증
        if token:
            logger.info(f"🔐 Socket.IO 연결 시도: sid={sid}, 토큰 존재: {bool(token)}, 토큰 길이: {len(token)}")
            payload = verify_token(token)
            if payload:
                user_id = payload.get('user_id')
                if user_id:
                    try:
                        user_id = int(user_id)
                        logger.info(f"✅ Socket.IO JWT 토큰 검증 성공: sid={sid}, user_id={user_id}")
                    except (ValueError, TypeError):
                        user_id = None
                        logger.warning(f"⚠️ user_id 변환 실패: {payload.get('user_id')}")
                else:
                    logger.warning(f"⚠️ 토큰에 user_id가 없음: sid={sid}")
            else:
                logger.warning(f"⚠️ Socket.IO JWT 토큰 검증 실패: sid={sid}")
                # 보안: 토큰 검증 실패 시 연결 거부
                logger.error(f"❌ JWT 토큰 검증 실패로 연결 거부: sid={sid}")
                return False  # 연결 거부
        else:
            logger.warning(f"⚠️ Socket.IO JWT 토큰이 없습니다: sid={sid}")
            # 보안: JWT 토큰 필수 (환경변수로 제어 가능)
            import os
            JWT_REQUIRED = os.getenv("JWT_REQUIRED", "true").lower() == "true"
            
            if JWT_REQUIRED:
                logger.error(f"❌ JWT 토큰 필수: 연결 거부: sid={sid}")
                return False  # 연결 거부
            else:
                logger.info(f"⚠️ JWT 토큰 선택사항 모드: 연결 허용 (테스트용): sid={sid}")
        
        # 연결 정보 저장
        self.connected_users[sid] = {
            'connected_at': datetime.now(),
            'rooms': [],
            'user_id': user_id,
            'project_id': project_id,
            'authenticated': user_id is not None
        }
        
        # 알림 수신을 위해 user_id Room에 자동으로 join (로그인 시)
        if user_id:
            try:
                user_room = str(user_id)
                await sio.enter_room(sid, user_room)
                
                # room_users 관리
                if user_room not in self.room_users:
                    self.room_users[user_room] = []
                if sid not in self.room_users[user_room]:
                    self.room_users[user_room].append(sid)
                
                # connected_users에 user_id Room 추가
                if user_room not in self.connected_users[sid]['rooms']:
                    self.connected_users[sid]['rooms'].append(user_room)
                
                logger.info(f"✅ 알림 수신을 위해 user_id Room에 자동 join: sid={sid}, user_id={user_id}, room={user_room}")
                
                # Socket.IO 연결 성공 시 스케줄 알림 처리 (비동기로 처리, 실패해도 연결은 계속)
                if token:
                    try:
                        from services.schedule_notification_service import ScheduleNotificationService
                        # 비동기 태스크로 실행 (연결을 블로킹하지 않음)
                        import asyncio
                        asyncio.create_task(
                            ScheduleNotificationService.check_and_broadcast_schedule_notifications(
                                user_id=user_id,
                                token=token,
                                socketio_service=self
                            )
                        )
                        logger.info(f"📅 [스케줄 알림] 처리 시작: user_id={user_id}")
                    except Exception as e:
                        logger.warning(f"⚠️ 스케줄 알림 처리 시작 실패 (연결은 계속 진행): {e}")
            except Exception as e:
                logger.warning(f"⚠️ user_id Room join 실패 (무시하고 계속): {e}")
        
        logger.info(f"🔗 클라이언트 연결 완료: sid={sid}, user_id={user_id}, project_id={project_id}, authenticated={user_id is not None}")
        return True  # 연결 허용
        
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
        """방 입장 (보안: JWT 토큰의 user_id와 클라이언트가 보낸 user_id 일치 확인)"""
        try:
            # 보안 검증: JWT 토큰에서 추출한 user_id와 클라이언트가 보낸 user_id 일치 확인
            if sid in self.connected_users:
                token_user_id = self.connected_users[sid].get('user_id')
                client_user_id = user_info.get('user_id') if user_info else None
                
                # 토큰이 있고 인증된 경우, user_id 일치 확인
                if token_user_id and self.connected_users[sid].get('authenticated', False):
                    if client_user_id and int(client_user_id) != int(token_user_id):
                        logger.warning(f"⚠️ 보안 경고: 토큰 user_id({token_user_id})와 클라이언트 user_id({client_user_id}) 불일치: sid={sid}")
                        await sio.emit('error', {
                            'message': f'보안 오류: 토큰의 사용자 ID와 일치하지 않습니다. 토큰 user_id={token_user_id}, 요청 user_id={client_user_id}',
                            'timestamp': datetime.now().isoformat()
                        }, room=sid)
                        return
                    # 클라이언트가 보낸 user_id가 없으면 토큰의 user_id 사용
                    if not client_user_id:
                        if user_info is None:
                            user_info = {}
                        user_info['user_id'] = token_user_id
                        logger.info(f"✅ 토큰에서 user_id 자동 설정: {token_user_id}")
            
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
            
            # 읽지 않은 메시지 개수 초기화 (채팅방 입장 시)
            # user_id는 user_info에서 가져오거나 토큰에서 가져온 user_id 사용
            current_user_id = user_info.get('user_id') if user_info else None
            if not current_user_id and sid in self.connected_users:
                current_user_id = self.connected_users[sid].get('user_id')
            
            if current_user_id:
                from redis_service import get_redis_service
                redis_service = get_redis_service()
                await redis_service.reset_unread_count(current_user_id, int(room))
                logger.info(f"✅ 읽지 않은 메시지 개수 초기화: user_id={current_user_id}, project_id={room}")
            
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
    
    async def send_notification(self, user_id: str, notification_data: Dict):
        """
        알림 전송 (사용자별 Room으로 전송)
        
        Args:
            user_id: 알림을 받을 사용자 ID (문자열)
            notification_data: 알림 데이터 딕셔너리
        """
        try:
            # 사용자 ID를 Room으로 사용하여 알림 전송
            await sio.emit('notification', notification_data, room=user_id)
            logger.info(f"📬 알림 전송: user_id={user_id}, type={notification_data.get('type')}")
        except Exception as e:
            logger.error(f"❌ 알림 전송 실패: {e}")
    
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
    """
    클라이언트 연결 이벤트
    
    Returns:
        bool: False 반환 시 연결 거부
    """
    result = await socketio_service.on_connect(sid, environ)
    if result is False:
        # 연결 거부
        await sio.disconnect(sid)
        return False
    return True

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
        
        # 텍스트 메시지인 경우 중복 방지 체크
        if message_type == 'TEXT':
            content = message_data.get('content', '').strip()
            if content:
                # 중복 요청 체크: 같은 sid에서 같은 room과 content를 3초 내에 보냈는지 확인
                request_key = (sid, str(room), content)
                now = datetime.now()
                
                # 경쟁 조건 방지: 체크와 기록을 원자적으로 수행
                if request_key in _pending_message_requests:
                    last_sent_time = _pending_message_requests[request_key]
                    time_diff = (now - last_sent_time).total_seconds()
                    
                    if time_diff < 3.0:  # 3초 내에 같은 메시지가 전송되었으면 무시
                        logger.warning(f"⚠️ 중복 메시지 전송 방지: sid={sid}, room={room}, content={content[:30]}..., {time_diff:.2f}초 전에 전송됨")
                        return
                
                # 전송 시간 기록 (중복 체크 후 즉시 기록)
                _pending_message_requests[request_key] = now
                
                # 5초 후 자동으로 제거 (메모리 정리)
                import asyncio
                async def cleanup():
                    await asyncio.sleep(5)
                    if request_key in _pending_message_requests:
                        del _pending_message_requests[request_key]
                asyncio.create_task(cleanup())
        
        if message_type == 'IMAGE':
            # 이미지 메시지 처리
            await handle_image_message(sid, room, message_data)
        else:
            # 텍스트 메시지 처리 (Redis + MySQL 저장)
            await handle_text_message(sid, room, message_data)

async def generate_canvas_object_id(canvas_id: int, layer_id: int) -> int:
    """
    Redis atomic increment로 즉시 ID 생성 (MySQL 저장 전)
    
    Args:
        canvas_id: 캔버스 ID
        layer_id: 레이어 ID
        
    Returns:
        int: 생성된 객체 ID
    """
    try:
        from redis_service import get_redis_service
        redis_service = get_redis_service()
        
        if not redis_service or not redis_service.redis_client:
            logger.warning("⚠️ Redis가 없어서 UUID 사용")
            import uuid
            # UUID를 숫자로 변환 (간단히 앞 8자리만 사용)
            return int(uuid.uuid4().hex[:8], 16)
        
        # Redis 키 생성: 전역적으로 유니크한 ID 생성 (레이어별이 아님)
        # canvas_layer_object_id는 PRIMARY KEY이므로 전역적으로 유니크해야 함
        key = f"canvas:global:next_object_id"
        
        # Atomic increment (원자적으로 증가)
        next_id = await redis_service.redis_client.incr(key)
        
        # 처음 실행 시 MySQL 전역 최대값과 동기화
        if next_id == 1:
            try:
                from db.database import AsyncSessionLocal
                from models.canvas import CanvasLayerObject
                from sqlalchemy import select, func
                
                async with AsyncSessionLocal() as db:
                    # 전역 최대 ID 조회 (모든 레이어 포함)
                    query = select(func.max(CanvasLayerObject.canvas_layer_object_id))
                    result = await db.execute(query)
                    max_id = result.scalar()
                    
                    if max_id:
                        # MySQL 최대값으로 Redis 초기화
                        await redis_service.redis_client.set(key, max_id)
                        # 다시 증가
                        next_id = await redis_service.redis_client.incr(key)
                        logger.info(f"✅ Redis ID 생성기 초기화: 전역 max_id={max_id}, next_id={next_id}")
            except Exception as e:
                logger.warning(f"⚠️ MySQL 최대값 조회 실패 (무시하고 계속): {e}")
        
        logger.debug(f"🔍 ID 생성: canvas_id={canvas_id}, layer_id={layer_id}, object_id={next_id}")
        return next_id
        
    except Exception as e:
        logger.error(f"❌ ID 생성 실패: {e}")
        import traceback
        logger.error(traceback.format_exc())
        # 실패 시 UUID 사용
        import uuid
        return int(uuid.uuid4().hex[:8], 16)

async def generate_canvas_comment_id(canvas_id: int, layer_id: int) -> int:
    """
    Redis atomic increment로 즉시 말풍선 ID 생성 (MySQL 저장 전)
    
    Args:
        canvas_id: 캔버스 ID
        layer_id: 레이어 ID
        
    Returns:
        int: 생성된 말풍선 ID (layer_comment_id)
    """
    try:
        from redis_service import get_redis_service
        redis_service = get_redis_service()
        
        if not redis_service or not redis_service.redis_client:
            logger.warning("⚠️ Redis가 없어서 UUID 사용")
            import uuid
            # UUID를 숫자로 변환 (간단히 앞 8자리만 사용)
            return int(uuid.uuid4().hex[:8], 16)
        
        # Redis 키 생성: 전역적으로 유니크한 말풍선 ID 생성
        # layer_comment_id는 PRIMARY KEY이므로 전역적으로 유니크해야 함
        key = f"canvas:global:next_comment_id"
        
        # Atomic increment (원자적으로 증가)
        next_id = await redis_service.redis_client.incr(key)
        
        # 처음 실행 시 MySQL 전역 최대값과 동기화
        if next_id == 1:
            try:
                from db.database import AsyncSessionLocal
                from models.canvas import CanvasLayerComment
                from sqlalchemy import select, func
                
                async with AsyncSessionLocal() as db:
                    # 전역 최대 ID 조회 (모든 레이어 포함)
                    query = select(func.max(CanvasLayerComment.layer_comment_id))
                    result = await db.execute(query)
                    max_id = result.scalar()
                    
                    if max_id:
                        # MySQL 최대값으로 Redis 초기화
                        await redis_service.redis_client.set(key, max_id)
                        # 다시 증가
                        next_id = await redis_service.redis_client.incr(key)
                        logger.info(f"✅ Redis 말풍선 ID 생성기 초기화: 전역 max_id={max_id}, next_id={next_id}")
            except Exception as e:
                logger.warning(f"⚠️ MySQL 최대값 조회 실패 (무시하고 계속): {e}")
        
        logger.debug(f"🔍 말풍선 ID 생성: canvas_id={canvas_id}, layer_id={layer_id}, comment_id={next_id}")
        return next_id
        
    except Exception as e:
        logger.error(f"❌ 말풍선 ID 생성 실패: {e}")
        import traceback
        logger.error(traceback.format_exc())
        # 실패 시 UUID 사용
        import uuid
        return int(uuid.uuid4().hex[:8], 16)

async def generate_message_id() -> int:
    """
    Redis atomic increment로 즉시 메시지 ID 생성 (MySQL 저장 전)
    
    Returns:
        int: 생성된 메시지 ID (message_id)
    """
    try:
        from redis_service import get_redis_service
        redis_service = get_redis_service()
        
        if not redis_service or not redis_service.redis_client:
            logger.error("❌ Redis 연결 실패 - MySQL에서 순차적 ID 조회 시도")
            # Redis가 없을 때 MySQL에서 순차적 ID 조회 후 +1
            # ⚠️ 동시성 문제가 있지만, 타임스탬프 기반 큰 ID 생성보다는 낫음
            # 초기화 로직에서 타임스탬프 기반 ID는 필터링되므로 문제 없음
            try:
                from db.database import AsyncSessionLocal
                from models.message import Message
                from sqlalchemy import select, func
                import time
                import random
                
                THRESHOLD = 1000000  # 100만 이상이면 타임스탬프 기반으로 간주
                
                async with AsyncSessionLocal() as db:
                    # 순차적 ID만 조회 (100만 미만)
                    query_sequential = select(func.max(Message.message_id)).where(
                        Message.message_id < THRESHOLD
                    )
                    result_sequential = await db.execute(query_sequential)
                    max_id_sequential = result_sequential.scalar()
                    
                    if max_id_sequential:
                        # 순차적 ID가 있으면 +1 (동시성 문제 있지만 최소화)
                        # 랜덤 0-99 추가로 동시 요청 시 중복 가능성 최소화
                        random_offset = random.randint(0, 99)
                        next_id = max_id_sequential + 1 + random_offset
                        logger.warning(f"⚠️ Redis 실패 - MySQL 순차적 ID 사용: max_id={max_id_sequential}, next_id={next_id} (동시성 주의)")
                        return next_id
                    else:
                        # 순차적 ID가 없으면 1부터 시작
                        next_id = 1 + random.randint(0, 99)
                        logger.warning(f"⚠️ Redis 실패 - MySQL 순차적 ID 없음, 1부터 시작: next_id={next_id}")
                        return next_id
            except Exception as mysql_error:
                logger.error(f"❌ MySQL 최대값 조회 실패: {mysql_error}")
                import traceback
                logger.error(traceback.format_exc())
                # MySQL 조회도 실패하면 타임스탬프 + 랜덤 조합 ID 생성 (최후의 수단)
                # ⚠️ 이 경우 큰 ID가 생성되지만, 초기화 로직에서 필터링됨
                import time
                import random
                timestamp_ms = int(time.time() * 1000)
                random_part = random.randint(0, 999)
                timestamp_id = timestamp_ms * 1000 + random_part
                logger.error(f"❌ 최후의 수단: 타임스탬프 기반 메시지 ID 생성: {timestamp_id} (초기화 시 필터링됨)")
                return timestamp_id
        
        # Redis 키 생성: 전역적으로 유니크한 메시지 ID 생성
        # message_id는 PRIMARY KEY이므로 전역적으로 유니크해야 함
        key = f"message:global:next_message_id"
        init_key = f"{key}:init"
        
        # 현재 Redis 값 확인 (초기화 여부와 관계없이 먼저 확인)
        current_redis_value = await redis_service.redis_client.get(key)
        current_redis_id = int(current_redis_value) if current_redis_value else 0
        
        # ⚠️ 안전성 체크: Redis에 큰 값이 저장되어 있으면 초기화 필요
        THRESHOLD = 1000000  # 100만 이상이면 타임스탬프 기반으로 간주
        needs_reinit = current_redis_id >= THRESHOLD
        
        # 먼저 초기화 플래그 확인 (원자적 연산)
        is_initialized = await redis_service.redis_client.get(init_key)
        
        # 큰 값이 있으면 플래그를 무시하고 재초기화 (안전하게)
        if needs_reinit:
            logger.warning(f"⚠️ Redis에 큰 ID 값 발견: {current_redis_id}, 재초기화 필요 (플래그 무시)")
            # 플래그를 삭제하여 재초기화 트리거 (원자적 연산)
            await redis_service.redis_client.delete(init_key)
            is_initialized = None  # 강제로 초기화 로직 실행
        
        if not is_initialized:
            # 아직 초기화되지 않았으면 MySQL 최대값으로 초기화 시도
            try:
                from db.database import AsyncSessionLocal
                from models.message import Message
                from sqlalchemy import select, func
                
                async with AsyncSessionLocal() as db:
                    # ⚠️ 타임스탬프/UUID 기반 큰 ID를 제외하고 순차적 ID만 조회
                    # 타임스탬프 기반 ID는 보통 매우 큰 숫자 (예: 1734400000000000 이상)
                    # 순차적 ID는 작은 숫자 (예: 1000 이하)
                    # 임계값: 1000000 이상이면 타임스탬프 기반으로 간주
                    THRESHOLD = 1000000  # 100만 이상이면 타임스탬프 기반으로 간주
                    
                    # 전체 최대값 조회
                    query_all = select(func.max(Message.message_id))
                    result_all = await db.execute(query_all)
                    max_id_all = result_all.scalar()
                    
                    # 순차적 ID만 조회 (100만 미만)
                    query_sequential = select(func.max(Message.message_id)).where(
                        Message.message_id < THRESHOLD
                    )
                    result_sequential = await db.execute(query_sequential)
                    max_id_sequential = result_sequential.scalar()
                    
                    # 현재 Redis 값 확인
                    current_redis_value = await redis_service.redis_client.get(key)
                    current_redis_id = int(current_redis_value) if current_redis_value else 0
                    
                    # 초기화 값 결정: 순차적 ID만 사용 (타임스탬프 기반 큰 ID 무시)
                    # ⚠️ 안전성: Redis에 이미 큰 값이 있어도, 순차적 ID가 있으면 그것을 사용
                    # 단, Redis 값이 순차적 ID보다 크면 Redis 값을 유지 (이미 생성된 ID와 충돌 방지)
                    if max_id_sequential:
                        # 순차적 ID가 있으면 그것을 사용
                        # 하지만 Redis에 이미 큰 값이 있으면, 그 값과 비교해서 더 큰 값 사용
                        # 이렇게 하면 재초기화 중에도 중복 ID 생성 방지
                        if current_redis_id >= THRESHOLD:
                            # Redis에 큰 값이 있으면, 순차적 ID로 재설정
                            init_value = max_id_sequential
                            logger.warning(f"⚠️ Redis 큰 값 재설정: Redis={current_redis_id} → 순차적 ID={max_id_sequential}")
                        else:
                            # Redis 값이 작으면, 둘 중 더 큰 값 사용
                            init_value = max(max_id_sequential, current_redis_id)
                        logger.info(f"✅ Redis 메시지 ID 생성기 초기화: 순차적 max_id={max_id_sequential}, 전체 max_id={max_id_all}, Redis current={current_redis_id}, init_value={init_value}")
                    elif max_id_all and max_id_all >= THRESHOLD:
                        # 순차적 ID는 없고 타임스탬프 기반 ID만 있는 경우
                        if current_redis_id >= THRESHOLD:
                            # Redis에도 큰 값이 있으면, 0부터 시작 (안전하게)
                            init_value = 0
                            logger.warning(f"⚠️ Redis 메시지 ID 생성기 초기화: 타임스탬프 기반 ID만 존재, Redis 큰 값 재설정: {current_redis_id} → 0")
                        else:
                            # Redis 값이 작으면 유지
                            init_value = current_redis_id
                            logger.warning(f"⚠️ Redis 메시지 ID 생성기 초기화: 타임스탬프 기반 ID만 존재 (max_id={max_id_all}), Redis 값 유지: {init_value}")
                    else:
                        # 테이블이 비어있거나 모든 ID가 작은 경우
                        if current_redis_id >= THRESHOLD:
                            # Redis에 큰 값이 있으면 0으로 재설정
                            init_value = 0
                            logger.warning(f"⚠️ Redis 큰 값 재설정: {current_redis_id} → 0")
                        else:
                            # Redis 값이 작으면 유지
                            init_value = max(current_redis_id, 0)
                        logger.info(f"✅ Redis 메시지 ID 생성기 초기화: 테이블 비어있음 또는 작은 ID만 존재, init_value={init_value}")
                    
                    # 원자적으로 Redis 초기화 (SETNX 사용)
                    # 여러 인스턴스가 동시에 시도해도 하나만 성공
                    # ⚠️ 안전성: SETNX는 키가 없을 때만 설정하므로, 이미 값이 있으면 설정 안됨
                    # 따라서 기존 값과 비교해서 더 큰 값으로만 업데이트
                    if current_redis_id >= THRESHOLD:
                        # 큰 값이면 강제로 재설정 (SET 사용, SETNX 아님)
                        await redis_service.redis_client.set(key, init_value)
                        set_result = True
                        logger.warning(f"⚠️ Redis 큰 값 강제 재설정: {current_redis_id} → {init_value}")
                    else:
                        # 작은 값이면 SETNX 사용 (원자적 초기화)
                        set_result = await redis_service.redis_client.setnx(key, init_value)
                    if set_result:
                        # 초기화 성공한 인스턴스만 플래그 설정
                        # TTL을 24시간으로 늘림 (1시간은 너무 짧음)
                        await redis_service.redis_client.set(init_key, "1", ex=86400)  # 24시간 TTL
                        logger.info(f"✅ Redis 메시지 ID 생성기 초기화 완료: init_value={init_value}")
                    else:
                        # 다른 인스턴스가 이미 초기화했음
                        logger.debug(f"🔍 Redis 메시지 ID 생성기 (다른 인스턴스가 초기화함)")
            except Exception as e:
                logger.warning(f"⚠️ MySQL 최대값 조회 실패 (무시하고 계속): {e}")
        
        # Atomic increment (원자적으로 증가)
        next_id = await redis_service.redis_client.incr(key)
        
        logger.debug(f"🔍 메시지 ID 생성: message_id={next_id}")
        return next_id
        
    except Exception as e:
        logger.error(f"❌ 메시지 ID 생성 실패: {e}")
        import traceback
        logger.error(traceback.format_exc())
        # 실패 시 타임스탬프 + 랜덤 조합 ID 생성
        # ⚠️ MySQL 기반 +1 로직은 동시성 문제로 인해 주석처리
        """
        # MySQL 최대값 기반 ID 생성 시도 (동시성 문제로 인해 주석처리)
        try:
            from db.database import AsyncSessionLocal
            from models.message import Message
            from sqlalchemy import select, func
            
            async with AsyncSessionLocal() as db:
                query = select(func.max(Message.message_id))
                result = await db.execute(query)
                max_id = result.scalar()
                
                if max_id:
                    next_id = max_id + 1
                    logger.info(f"✅ 예외 처리: MySQL 기반 메시지 ID 생성: max_id={max_id}, next_id={next_id}")
                    return next_id
                else:
                    logger.warning("⚠️ 예외 처리: MySQL 테이블 비어있음, 1 반환")
                    return 1
        except Exception as mysql_error:
            logger.error(f"❌ 예외 처리: MySQL 최대값 조회도 실패: {mysql_error}")
        """
        
        # 최후의 수단: 타임스탬프 + 랜덤 조합 ID
        import time
        import random
        timestamp_ms = int(time.time() * 1000)
        random_part = random.randint(0, 999)
        timestamp_id = timestamp_ms * 1000 + random_part
        logger.warning(f"⚠️ 최후의 수단: 타임스탬프 기반 메시지 ID 생성: {timestamp_id}")
        return timestamp_id

async def generate_canvas_thread_id() -> int:
    """
    Redis atomic increment로 즉시 댓글(thread) ID 생성 (MySQL 저장 전)
    
    Returns:
        int: 생성된 댓글 ID (thread_id)
    """
    try:
        from redis_service import get_redis_service
        redis_service = get_redis_service()
        
        if not redis_service or not redis_service.redis_client:
            logger.warning("⚠️ Redis가 없어서 UUID 사용")
            import uuid
            # UUID를 숫자로 변환 (간단히 앞 8자리만 사용)
            return int(uuid.uuid4().hex[:8], 16)
        
        # Redis 키 생성: 전역적으로 유니크한 댓글 ID 생성
        # thread_id는 PRIMARY KEY이므로 전역적으로 유니크해야 함
        key = f"canvas:global:next_thread_id"
        
        # Atomic increment (원자적으로 증가)
        next_id = await redis_service.redis_client.incr(key)
        
        # 처음 실행 시 MySQL 전역 최대값과 동기화
        if next_id == 1:
            try:
                from db.database import AsyncSessionLocal
                from models.canvas import CanvasCommentThread
                from sqlalchemy import select, func
                
                async with AsyncSessionLocal() as db:
                    # 전역 최대 ID 조회
                    query = select(func.max(CanvasCommentThread.thread_id))
                    result = await db.execute(query)
                    max_id = result.scalar()
                    
                    if max_id:
                        # MySQL 최대값으로 Redis 초기화
                        await redis_service.redis_client.set(key, max_id)
                        # 다시 증가
                        next_id = await redis_service.redis_client.incr(key)
                        logger.info(f"✅ Redis 댓글 ID 생성기 초기화: 전역 max_id={max_id}, next_id={next_id}")
            except Exception as e:
                logger.warning(f"⚠️ MySQL 최대값 조회 실패 (무시하고 계속): {e}")
        
        logger.debug(f"🔍 댓글 ID 생성: thread_id={next_id}")
        return next_id
        
    except Exception as e:
        logger.error(f"❌ 댓글 ID 생성 실패: {e}")
        import traceback
        logger.error(traceback.format_exc())
        # 실패 시 UUID 사용
        import uuid
        return int(uuid.uuid4().hex[:8], 16)

@sio.event
async def canvas_draw(sid, data):
    """캔버스 그리기 이벤트"""
    room = data.get('room')
    canvas_data = data.get('canvas_data', {})
    logger.info(f"📥 canvas_draw 요청 수신: room={room}, canvas_data keys={list(canvas_data.keys())}")
    if room and canvas_data:
        # 1. 사용자 정보 확인
        user_info = socketio_service.connected_users.get(sid, {})
        user_id = user_info.get('user_id')
        
        if not user_id:
            logger.warning(f"⚠️ 사용자 ID 없음: sid={sid}")
            await sio.emit('error', {
                'message': '인증이 필요합니다.',
                'timestamp': datetime.now().isoformat()
            }, room=sid)
            return
        
        # 2. canvas_id와 layer_id 확인
        canvas_id = canvas_data.get('canvas_id')
        layer_id = canvas_data.get('layer_id')
        
        if not canvas_id or not layer_id:
            logger.warning(f"⚠️ canvas_id 또는 layer_id 없음: {canvas_data}")
            await sio.emit('error', {
                'message': 'canvas_id와 layer_id가 필요합니다.',
                'timestamp': datetime.now().isoformat()
            }, room=sid)
            return
        
        # 3. 레이어 존재 여부 확인 (자동 생성 없음)
        try:
            from db.database import AsyncSessionLocal
            from models.canvas import CanvasLayer
            from sqlalchemy import select
            
            async with AsyncSessionLocal() as db:
                # canvas_id와 layer_id 모두 확인 (다른 캔버스의 레이어 사용 방지)
                layer_query = select(CanvasLayer).where(
                    CanvasLayer.canvas_layer_id == int(layer_id),
                    CanvasLayer.canvas_id == int(canvas_id)  # canvas_id도 함께 확인
                )
                layer_result = await db.execute(layer_query)
                layer = layer_result.scalar_one_or_none()
                
                if not layer:
                    logger.error(f"❌ 레이어가 존재하지 않음: layer_id={layer_id}, canvas_id={canvas_id}, user_id={user_id}")
                    await sio.emit('error', {
                        'message': f'유효하지 않은 레이어 ID입니다. (layer_id={layer_id}, canvas_id={canvas_id})',
                        'timestamp': datetime.now().isoformat()
                    }, room=sid)
                    return  # 요청 거부
                
                # 레이어 소유자 확인
                if layer.user_id != user_id:
                    logger.warning(f"⚠️ 레이어 소유자 불일치: layer.user_id={layer.user_id}, request_user_id={user_id}")
                    await sio.emit('error', {
                        'message': '본인의 레이어만 사용할 수 있습니다.',
                        'timestamp': datetime.now().isoformat()
                    }, room=sid)
                    return
                
                logger.info(f"✅ 레이어 검증 완료: layer_id={layer_id}, user_id={user_id}, canvas_id={layer.canvas_id}")
                
        except Exception as e:
            logger.error(f"❌ 레이어 확인 실패: {e}")
            import traceback
            logger.error(traceback.format_exc())
            await sio.emit('error', {
                'message': f'레이어 확인 실패: {str(e)}',
                'timestamp': datetime.now().isoformat()
            }, room=sid)
            return
        
        # 4. 즉시 ID 생성 (MySQL 저장 전, Redis atomic increment 사용)
        object_id = await generate_canvas_object_id(canvas_id, layer_id)
        
        # 5. ID를 canvas_data에 포함
        canvas_data['canvas_layer_object_id'] = object_id
        
        # 5-1. PEN 타입인 경우 x, y를 points[0]으로 설정 (처음 그릴 때 x, y가 null인 경우 방지)
        if canvas_data.get('object_type') == 'PEN' and canvas_data.get('points'):
            points = canvas_data.get('points', [])
            if points and len(points) > 0:
                first_point = points[0]
                if not canvas_data.get('x') and not canvas_data.get('y'):
                    canvas_data['x'] = first_point.get('x') if isinstance(first_point, dict) else getattr(first_point, 'x', None)
                    canvas_data['y'] = first_point.get('y') if isinstance(first_point, dict) else getattr(first_point, 'y', None)
                    logger.info(f"📍 PEN 타입 객체 x, y 설정: x={canvas_data.get('x')}, y={canvas_data.get('y')}, points_count={len(points)}")
        
        # 6. 즉시 브로드캐스트 (ID 포함, 모든 사람에게 - 요청자 포함)
        await socketio_service.send_canvas_update(room, canvas_data, skip_sid=None)
        
        # 7. Redis에 저장 (ID 확정됨)
        await save_canvas_to_redis(sid, room, canvas_data)
        
        # 8. Kafka로 전송 (비동기 MySQL 저장, ID는 이미 확정)
        await send_canvas_to_kafka(sid, room, canvas_data)

@sio.event
async def canvas_erase(sid, data):
    """캔버스 객체 삭제 이벤트 (지우개 기능)"""
    room = data.get('room')
    erase_data = data.get('erase_data', {})
    
    if room and erase_data:
        try:
            # 사용자 정보 가져오기
            user_info = socketio_service.connected_users.get(sid, {})
            user_id = user_info.get('user_id')
            
            if not user_id:
                logger.warning(f"⚠️ 사용자 ID 없음: sid={sid}, 삭제 요청 무시")
                await sio.emit('error', {
                    'message': '인증이 필요합니다.',
                    'timestamp': datetime.now().isoformat()
                }, room=sid)
                return
            
            # 삭제할 객체 정보 추출
            canvas_id = erase_data.get('canvas_id')
            layer_id = erase_data.get('layer_id')
            object_id = erase_data.get('object_id')  # canvas_layer_object_id
            
            if not all([canvas_id, layer_id, object_id]):
                logger.warning(f"⚠️ 삭제 정보 불완전: canvas_id={canvas_id}, layer_id={layer_id}, object_id={object_id}")
                await sio.emit('error', {
                    'message': '삭제할 객체 정보가 불완전합니다.',
                    'timestamp': datetime.now().isoformat()
                }, room=sid)
                return
            
            logger.info(f"🗑️ 캔버스 객체 삭제 요청: canvas_id={canvas_id}, layer_id={layer_id}, object_id={object_id}, user_id={user_id}")
            
            # 보안 검증: 레이어 소유자 확인 (본인 레이어의 객체만 삭제 가능)
            try:
                from db.database import AsyncSessionLocal
                from models.canvas import CanvasLayer
                from sqlalchemy import select
                
                async with AsyncSessionLocal() as db:
                    # 레이어 조회
                    layer_query = select(CanvasLayer).where(
                        CanvasLayer.canvas_layer_id == layer_id
                    )
                    layer_result = await db.execute(layer_query)
                    layer = layer_result.scalar_one_or_none()
                    
                    if not layer:
                        logger.warning(f"⚠️ 레이어를 찾을 수 없음: layer_id={layer_id}")
                        await sio.emit('error', {
                            'message': '레이어를 찾을 수 없습니다.',
                            'timestamp': datetime.now().isoformat()
                        }, room=sid)
                        return
                    
                    # 본인 레이어인지 확인
                    if layer.user_id != user_id:
                        logger.warning(f"⚠️ 권한 없음: 레이어 소유자={layer.user_id}, 요청자={user_id}")
                        await sio.emit('error', {
                            'message': '본인이 그린 객체만 삭제할 수 있습니다.',
                            'timestamp': datetime.now().isoformat()
                        }, room=sid)
                        return
                    
                    logger.info(f"✅ 레이어 소유자 확인 완료: layer_id={layer_id}, owner={layer.user_id}, requester={user_id}")
                    
            except Exception as e:
                logger.error(f"❌ 레이어 소유자 확인 실패: {e}")
                import traceback
                logger.error(traceback.format_exc())
                await sio.emit('error', {
                    'message': f'삭제 권한 확인 실패: {str(e)}',
                    'timestamp': datetime.now().isoformat()
                }, room=sid)
                return
            
            # 1. 즉시 브로드캐스트 (실시간성)
            await socketio_service.send_canvas_update(room, {
                'action': 'erase',
                'canvas_id': canvas_id,
                'layer_id': layer_id,
                'object_id': object_id
            }, skip_sid=None)  # 모든 사용자에게 전송 (전송자 포함)
            
            # 2. Redis에서 제거 (실패해도 계속 진행 - DB 삭제가 중요)
            from redis_service import get_redis_service
            redis_service = get_redis_service()
            redis_deleted = await redis_service.remove_canvas_object(canvas_id, layer_id, object_id)
            if not redis_deleted:
                logger.warning(f"⚠️ Redis에서 객체를 찾을 수 없음 (이미 삭제되었거나 아직 저장 안됨): canvas_id={canvas_id}, layer_id={layer_id}, object_id={object_id}")
                # Redis 삭제 실패는 무시하고 계속 진행 (MySQL 삭제가 중요)
            
            # 3. Kafka로 전송 (MySQL 삭제용 - chat-consumer가 처리)
            from services.kafka_service import get_kafka_service
            kafka_service = get_kafka_service()
            
            kafka_message = {
                "layer_id": layer_id,
                "user_id": user_id,
                "project_id": int(room),
                "object_id": object_id
            }
            
            success = kafka_service.send_canvas_event(
                event_type="canvas_object_deleted",
                canvas_id=str(canvas_id),
                data=kafka_message
            )
            
            if success:
                logger.info(f"✅ 캔버스 객체 삭제 완료: canvas_id={canvas_id}, layer_id={layer_id}, object_id={object_id}, user_id={user_id}")
            else:
                logger.warning(f"⚠️ 캔버스 객체 삭제 Kafka 전송 실패: canvas_id={canvas_id}, object_id={object_id}")
            
        except Exception as e:
            logger.error(f"❌ 캔버스 객체 삭제 실패: {e}")
            import traceback
            logger.error(traceback.format_exc())
            await sio.emit('error', {
                'message': f'객체 삭제 실패: {str(e)}',
                'timestamp': datetime.now().isoformat()
            }, room=sid)

@sio.event
async def canvas_object_move(sid, data):
    """캔버스 객체 위치 이동 이벤트"""
    room = data.get('room')
    move_data = data.get('move_data', {})
    
    if room and move_data:
        try:
            # 사용자 정보 가져오기
            user_info = socketio_service.connected_users.get(sid, {})
            user_id = user_info.get('user_id')
            
            if not user_id:
                logger.warning(f"⚠️ 사용자 ID 없음: sid={sid}, 이동 요청 무시")
                await sio.emit('error', {
                    'message': '인증이 필요합니다.',
                    'timestamp': datetime.now().isoformat()
                }, room=sid)
                return
            
            # 이동할 객체 정보 추출
            canvas_id = move_data.get('canvas_id')
            layer_id = move_data.get('layer_id')
            object_id = move_data.get('object_id')  # canvas_layer_object_id
            new_x = move_data.get('new_x')
            new_y = move_data.get('new_y')
            new_points = move_data.get('new_points')  # PEN 타입인 경우 이동된 points 배열
            
            if not all([canvas_id, layer_id, object_id, new_x is not None, new_y is not None]):
                logger.warning(f"⚠️ 이동 정보 불완전: canvas_id={canvas_id}, layer_id={layer_id}, object_id={object_id}, new_x={new_x}, new_y={new_y}")
                await sio.emit('error', {
                    'message': '이동할 객체 정보가 불완전합니다.',
                    'timestamp': datetime.now().isoformat()
                }, room=sid)
                return
            
            logger.info(f"📍 캔버스 객체 이동 요청: canvas_id={canvas_id}, layer_id={layer_id}, object_id={object_id}, new_x={new_x}, new_y={new_y}, user_id={user_id}, has_points={new_points is not None}")
            
            # 보안 검증: 레이어 소유자 확인 (본인 레이어의 객체만 이동 가능)
            # ⚠️ 중요: 권한 체크 실패 시 반드시 return하여 이후 로직 실행 방지
            layer_owner_id = None
            try:
                from db.database import AsyncSessionLocal
                from models.canvas import CanvasLayer
                from sqlalchemy import select
                
                async with AsyncSessionLocal() as db:
                    # canvas_id와 layer_id 모두 확인 (다른 캔버스의 레이어 사용 방지)
                    layer_query = select(CanvasLayer).where(
                        CanvasLayer.canvas_layer_id == int(layer_id),
                        CanvasLayer.canvas_id == int(canvas_id)  # canvas_id도 함께 확인
                    )
                    layer_result = await db.execute(layer_query)
                    layer = layer_result.scalar_one_or_none()
                    
                    if not layer:
                        logger.warning(f"⚠️ 레이어를 찾을 수 없음: layer_id={layer_id}, canvas_id={canvas_id}, user_id={user_id}")
                        await sio.emit('error', {
                            'message': f'유효하지 않은 레이어 ID입니다. (layer_id={layer_id}, canvas_id={canvas_id})',
                            'timestamp': datetime.now().isoformat()
                        }, room=sid)
                        return  # 반드시 return하여 이후 로직 실행 방지
                    
                    layer_owner_id = layer.user_id
                    
                    # 본인 레이어인지 확인
                    if layer.user_id != user_id:
                        logger.warning(f"⚠️ 권한 없음: 레이어 소유자={layer.user_id}, 요청자={user_id}, layer_id={layer_id}, canvas_id={canvas_id}")
                        await sio.emit('error', {
                            'message': '본인이 그린 객체만 이동할 수 있습니다.',
                            'timestamp': datetime.now().isoformat()
                        }, room=sid)
                        return  # 반드시 return하여 이후 로직 실행 방지
                    
                    logger.info(f"✅ 레이어 소유자 확인 완료: layer_id={layer_id}, canvas_id={canvas_id}, owner={layer.user_id}, requester={user_id}")
                    
            except Exception as e:
                logger.error(f"❌ 레이어 소유자 확인 실패: {e}")
                import traceback
                logger.error(traceback.format_exc())
                await sio.emit('error', {
                    'message': f'이동 권한 확인 실패: {str(e)}',
                    'timestamp': datetime.now().isoformat()
                }, room=sid)
                return  # 반드시 return하여 이후 로직 실행 방지
            
            # 추가 안전장치: 권한 체크가 실패했을 경우를 대비한 이중 체크
            if layer_owner_id is None or layer_owner_id != user_id:
                logger.error(f"❌ 권한 체크 실패 (이중 체크): layer_owner_id={layer_owner_id}, user_id={user_id}, layer_id={layer_id}, canvas_id={canvas_id}")
                await sio.emit('error', {
                    'message': '이동 권한이 없습니다.',
                    'timestamp': datetime.now().isoformat()
                }, room=sid)
                return  # 반드시 return하여 이후 로직 실행 방지
            
            # 1. 즉시 브로드캐스트 (실시간성)
            broadcast_data = {
                'action': 'object_move',
                'canvas_id': canvas_id,
                'layer_id': layer_id,
                'object_id': object_id,
                'new_x': new_x,
                'new_y': new_y
            }
            # PEN 타입인 경우 points 배열도 함께 브로드캐스트
            if new_points:
                broadcast_data['new_points'] = new_points
            
            await socketio_service.send_canvas_update(room, broadcast_data, skip_sid=None)  # 모든 사용자에게 전송 (전송자 포함)
            
            # 2. Redis에서 위치 업데이트 (실패해도 계속 진행 - DB 업데이트가 중요)
            from redis_service import get_redis_service
            redis_service = get_redis_service()
            redis_updated = await redis_service.update_canvas_object_position(
                canvas_id, layer_id, object_id, new_x, new_y, new_points
            )
            if not redis_updated:
                logger.warning(f"⚠️ Redis에서 객체를 찾을 수 없음 (이미 삭제되었거나 아직 저장 안됨): canvas_id={canvas_id}, layer_id={layer_id}, object_id={object_id}")
                # Redis 업데이트 실패는 무시하고 계속 진행 (MySQL 업데이트가 중요)
            
            # 3. Kafka로 전송 (MySQL 업데이트용 - chat-consumer가 처리)
            from services.kafka_service import get_kafka_service
            kafka_service = get_kafka_service()
            
            kafka_message = {
                "layer_id": layer_id,
                "user_id": user_id,
                "project_id": int(room),
                "object_id": object_id,
                "new_x": new_x,
                "new_y": new_y
            }
            # PEN 타입인 경우 points 배열도 함께 전송
            if new_points:
                kafka_message["new_points"] = new_points
            
            success = kafka_service.send_canvas_event(
                event_type="canvas_object_moved",
                canvas_id=str(canvas_id),
                data=kafka_message
            )
            
            if success:
                logger.info(f"✅ 캔버스 객체 이동 완료: canvas_id={canvas_id}, layer_id={layer_id}, object_id={object_id}, new_x={new_x}, new_y={new_y}, user_id={user_id}")
            else:
                logger.warning(f"⚠️ 캔버스 객체 이동 Kafka 전송 실패: canvas_id={canvas_id}, object_id={object_id}")
            
        except Exception as e:
            logger.error(f"❌ 캔버스 객체 이동 실패: {e}")
            import traceback
            logger.error(traceback.format_exc())
            await sio.emit('error', {
                'message': f'객체 이동 실패: {str(e)}',
                'timestamp': datetime.now().isoformat()
            }, room=sid)

@sio.event
async def canvas_comment_create(sid, data):
    """말풍선 생성 이벤트 (첫 댓글 포함)"""
    room = data.get('room')
    comment_data = data.get('comment_data', {})
    
    if room and comment_data:
        try:
            # 사용자 정보 확인
            user_info = socketio_service.connected_users.get(sid, {})
            user_id = user_info.get('user_id')
            
            if not user_id:
                logger.warning(f"⚠️ 사용자 ID 없음: sid={sid}")
                await sio.emit('error', {
                    'message': '인증이 필요합니다.',
                    'timestamp': datetime.now().isoformat()
                }, room=sid)
                return
            
            # 필수 데이터 확인
            canvas_id = comment_data.get('canvas_id')
            layer_id = comment_data.get('layer_id')
            x = comment_data.get('x')
            y = comment_data.get('y')
            content = comment_data.get('content')
            
            if not all([canvas_id, layer_id, x is not None, y is not None, content]):
                logger.warning(f"⚠️ 필수 데이터 누락: {comment_data}")
                await sio.emit('error', {
                    'message': '필수 데이터가 누락되었습니다.',
                    'timestamp': datetime.now().isoformat()
                }, room=sid)
                return
            
            logger.info(f"💬 말풍선 생성 요청: canvas_id={canvas_id}, layer_id={layer_id}, user_id={user_id}, x={x}, y={y}")
            
            # user_id로 프로필 이미지 및 닉네임 조회
            profile_image = None
            nickname = None
            try:
                from db.database import AsyncSessionLocal
                from models.user import User
                from sqlalchemy import select
                
                async with AsyncSessionLocal() as db:
                    user_query = select(User).where(
                        User.user_id == int(user_id)
                    )
                    user_result = await db.execute(user_query)
                    user = user_result.scalar_one_or_none()
                    
                    if user:
                        profile_image = user.profile_image
                        nickname = user.nickname or user.name  # 닉네임이 없으면 이름 사용
                        logger.info(f"✅ 사용자 정보 조회 완료: user_id={user_id}, profile_image={profile_image}, nickname={nickname}")
                    else:
                        logger.warning(f"⚠️ 사용자를 찾을 수 없음: user_id={user_id}")
            except Exception as e:
                logger.warning(f"⚠️ 사용자 정보 조회 실패 (무시하고 계속): {e}")
            
            # 레이어 소유자 확인 (본인 레이어에만 말풍선 생성 가능)
            try:
                from db.database import AsyncSessionLocal
                from models.canvas import CanvasLayer
                from sqlalchemy import select
                
                async with AsyncSessionLocal() as db:
                    layer_query = select(CanvasLayer).where(
                        CanvasLayer.canvas_layer_id == int(layer_id)
                    )
                    layer_result = await db.execute(layer_query)
                    layer = layer_result.scalar_one_or_none()
                    
                    if not layer:
                        logger.warning(f"⚠️ 레이어를 찾을 수 없음: layer_id={layer_id}")
                        await sio.emit('error', {
                            'message': '레이어를 찾을 수 없습니다.',
                            'timestamp': datetime.now().isoformat()
                        }, room=sid)
                        return
                    
                    # 본인 레이어인지 확인
                    if layer.user_id != user_id:
                        logger.warning(f"⚠️ 권한 없음: 레이어 소유자={layer.user_id}, 요청자={user_id}")
                        await sio.emit('error', {
                            'message': '본인의 레이어에만 말풍선을 생성할 수 있습니다.',
                            'timestamp': datetime.now().isoformat()
                        }, room=sid)
                        return
                    
                    logger.info(f"✅ 레이어 소유자 확인 완료: layer_id={layer_id}")
            
            except Exception as e:
                logger.error(f"❌ 레이어 확인 실패: {e}")
                import traceback
                logger.error(traceback.format_exc())
                await sio.emit('error', {
                    'message': f'레이어 확인 실패: {str(e)}',
                    'timestamp': datetime.now().isoformat()
                }, room=sid)
                return
            
            # 1. 즉시 ID 생성 (MySQL 저장 전, Redis atomic increment 사용)
            logger.info(f"🔍 말풍선 ID 생성 시작: canvas_id={canvas_id}, layer_id={layer_id}, user_id={user_id}")
            comment_id = await generate_canvas_comment_id(canvas_id, layer_id)
            logger.info(f"✅ 말풍선 ID 생성 완료: layer_comment_id={comment_id}")
            
            # 첫 번째 댓글의 thread_id도 즉시 생성 (즉시 삭제 가능하도록)
            thread_id = await generate_canvas_thread_id()
            logger.info(f"✅ 첫 댓글 ID 생성 완료: thread_id={thread_id}")
            
            # 2. ID를 comment_data에 포함 (프로필 이미지, 닉네임, thread_id 포함)
            comment_update_data = {
                'action': 'comment_create',
                'layer_comment_id': comment_id,  # Redis에서 생성한 ID 즉시 포함
                'thread_id': thread_id,  # 첫 번째 댓글의 thread_id 포함
                'canvas_id': canvas_id,
                'layer_id': layer_id,
                'x': x,
                'y': y,
                'creator_id': user_id,
                'profile_image': profile_image,  # 프로필 이미지 포함 (브로드캐스트용)
                'nickname': nickname,  # 생성자 닉네임 포함
                'content': content,
                'timestamp': datetime.now().isoformat()
            }
            logger.info(f"📦 말풍선 데이터 구성 완료: layer_comment_id={comment_id}, profile_image={profile_image}")
            logger.debug(f"📦 전체 데이터: {comment_update_data}")
            
            # 3. 즉시 브로드캐스트 (프로필 이미지 포함, 모든 사람에게 - 요청자 포함)
            logger.info(f"📡 말풍선 브로드캐스트 시작: room={room}, layer_comment_id={comment_id}, profile_image={profile_image}")
            await socketio_service.send_canvas_update(room, comment_update_data, skip_sid=None)
            logger.info(f"✅ 말풍선 브로드캐스트 완료: room={room}, layer_comment_id={comment_id}")
            
            # 4. Redis에 저장 (프로필 이미지 포함, ID 확정됨)
            logger.info(f"💾 Redis 저장 시작: canvas_id={canvas_id}, layer_id={layer_id}, layer_comment_id={comment_id}, profile_image={profile_image}")
            await save_comment_to_redis(sid, room, comment_update_data)
            logger.info(f"✅ Redis 저장 완료: layer_comment_id={comment_id}, profile_image={profile_image}")
            
            # 5. Kafka로 전송 (프로필 이미지 포함, 비동기 MySQL 저장, ID는 이미 확정)
            logger.info(f"📨 Kafka 전송 시작: event_type=comment_created, layer_comment_id={comment_id}, profile_image={profile_image}")
            await send_comment_to_kafka(sid, room, comment_update_data, 'comment_created')
            logger.info(f"✅ Kafka 전송 완료: layer_comment_id={comment_id}, profile_image={profile_image}")
            
            logger.info(f"✅ 말풍선 생성 요청 처리 완료: canvas_id={canvas_id}, layer_id={layer_id}, user_id={user_id}, layer_comment_id={comment_id}")
            
        except Exception as e:
            logger.error(f"❌ 말풍선 생성 실패: {e}")
            import traceback
            logger.error(traceback.format_exc())
            await sio.emit('error', {
                'message': f'말풍선 생성 실패: {str(e)}',
                'timestamp': datetime.now().isoformat()
            }, room=sid)

# 중복 댓글 전송 방지를 위한 딕셔너리 (sid별로 관리)
_pending_comment_requests = {}  # {(sid, layer_comment_id, content): timestamp}

# 중복 메시지 전송 방지를 위한 딕셔너리 (sid별로 관리)
_pending_message_requests = {}  # {(sid, room, content): timestamp}

@sio.event
async def canvas_comment_add(sid, data):
    """기존 말풍선에 댓글 추가 이벤트"""
    room = data.get('room')
    thread_data = data.get('thread_data', {})
    
    if room and thread_data:
        try:
            # 사용자 정보 확인
            user_info = socketio_service.connected_users.get(sid, {})
            user_id = user_info.get('user_id')
            
            if not user_id:
                logger.warning(f"⚠️ 사용자 ID 없음: sid={sid}")
                await sio.emit('error', {
                    'message': '인증이 필요합니다.',
                    'timestamp': datetime.now().isoformat()
                }, room=sid)
                return
            
            # 필수 데이터 확인
            layer_comment_id = thread_data.get('layer_comment_id')
            content = thread_data.get('content')
            
            if not all([layer_comment_id, content]):
                logger.warning(f"⚠️ 필수 데이터 누락: {thread_data}")
                await sio.emit('error', {
                    'message': 'layer_comment_id와 content가 필요합니다.',
                    'timestamp': datetime.now().isoformat()
                }, room=sid)
                return
            
            # 중복 요청 체크: 같은 sid에서 같은 layer_comment_id와 content를 3초 내에 보냈는지 확인
            request_key = (sid, int(layer_comment_id), content.strip())
            now = datetime.now()
            
            logger.info(f"🔍 백엔드 중복 체크 시작: sid={sid}, layer_comment_id={layer_comment_id}, content={content[:30]}..., request_key={request_key}, pending_keys={list(_pending_comment_requests.keys())}")
            
            if request_key in _pending_comment_requests:
                last_request_time = _pending_comment_requests[request_key]
                time_diff = (now - last_request_time).total_seconds()
                
                logger.warning(f"⚠️ 중복 댓글 요청 감지: sid={sid}, layer_comment_id={layer_comment_id}, content={content[:30]}..., {time_diff:.2f}초 전에 요청됨")
                
                if time_diff < 3.0:  # 3초 이내
                    logger.warning(f"⚠️ 중복 요청 거부: {time_diff:.2f}초 전에 동일한 요청이 있었습니다.")
                    await sio.emit('error', {
                        'message': '중복 요청입니다. 잠시 후 다시 시도해주세요.',
                        'timestamp': datetime.now().isoformat()
                    }, room=sid)
                    return
            
            # 요청 시간 기록
            _pending_comment_requests[request_key] = now
            logger.info(f"✅ 요청 시간 기록: request_key={request_key}, now={now}")
            
            # 5초 후 자동으로 제거 (메모리 정리)
            async def cleanup_request():
                await asyncio.sleep(5)
                if request_key in _pending_comment_requests:
                    del _pending_comment_requests[request_key]
                    logger.debug(f"🧹 요청 키 정리: request_key={request_key}")
            asyncio.create_task(cleanup_request())
            
            logger.info(f"💬 댓글 추가 요청 처리 시작: layer_comment_id={layer_comment_id}, user_id={user_id}, content={content[:30]}...")
            
            # 말풍선 존재 확인 및 canvas_id, layer_id 조회 (같은 세션 내에서)
            canvas_id = None
            layer_id = None
            profile_image = None
            
            try:
                from db.database import AsyncSessionLocal
                from models.canvas import CanvasLayerComment, CanvasLayer
                from models.user import User
                from sqlalchemy import select
                from sqlalchemy.orm import selectinload
                
                async with AsyncSessionLocal() as db:
                    # 말풍선과 레이어를 함께 조회 (selectinload로 관계 로딩)
                    comment_query = select(CanvasLayerComment).options(
                        selectinload(CanvasLayerComment.layer)
                    ).where(
                        CanvasLayerComment.layer_comment_id == int(layer_comment_id)
                    )
                    comment_result = await db.execute(comment_query)
                    comment = comment_result.scalar_one_or_none()
                    
                    if not comment:
                        logger.warning(f"⚠️ 말풍선을 찾을 수 없음: layer_comment_id={layer_comment_id}")
                        await sio.emit('error', {
                            'message': '말풍선을 찾을 수 없습니다.',
                            'timestamp': datetime.now().isoformat()
                        }, room=sid)
                        return
                    
                    # 세션 내에서 canvas_id와 layer_id 가져오기
                    canvas_id = comment.layer.canvas_id
                    layer_id = comment.layer.canvas_layer_id
                    
                    logger.debug(f"✅ 말풍선 존재 확인: layer_comment_id={layer_comment_id}, canvas_id={canvas_id}, layer_id={layer_id}")
            
            except Exception as e:
                logger.error(f"❌ 말풍선 확인 실패: {e}")
                import traceback
                logger.error(traceback.format_exc())
                await sio.emit('error', {
                    'message': f'말풍선 확인 실패: {str(e)}',
                    'timestamp': datetime.now().isoformat()
                }, room=sid)
                return
            
            # user_id로 프로필 이미지 및 닉네임 조회
            nickname = None
            try:
                from db.database import AsyncSessionLocal
                from models.user import User
                from sqlalchemy import select
                
                async with AsyncSessionLocal() as db:
                    user_query = select(User).where(
                        User.user_id == int(user_id)
                    )
                    user_result = await db.execute(user_query)
                    user = user_result.scalar_one_or_none()
                    
                    if user:
                        profile_image = user.profile_image
                        nickname = user.nickname or user.name  # 닉네임이 없으면 이름 사용
                        logger.info(f"✅ 사용자 정보 조회 완료: user_id={user_id}, profile_image={profile_image}, nickname={nickname}")
                    else:
                        logger.warning(f"⚠️ 사용자를 찾을 수 없음: user_id={user_id}")
            except Exception as e:
                logger.warning(f"⚠️ 사용자 정보 조회 실패 (무시하고 계속): {e}")
            
            # Redis에서 thread_id 즉시 생성 (즉시 삭제 가능하도록)
            thread_id = await generate_canvas_thread_id()
            logger.info(f"✅ 댓글 ID 생성 완료: thread_id={thread_id}")
            
            # 1. 즉시 브로드캐스트 (프로필 이미지, 닉네임, thread_id 포함, 모든 사람에게)
            comment_update_data = {
                'action': 'comment_add_thread',
                'thread_id': thread_id,  # Redis에서 생성한 thread_id 포함
                'layer_comment_id': layer_comment_id,
                'canvas_id': canvas_id,  # 프론트엔드에서 필터링을 위해 추가
                'layer_id': layer_id,  # 프론트엔드에서 필터링을 위해 추가
                'user_id': user_id,
                'profile_image': profile_image,  # 프로필 이미지 포함
                'nickname': nickname,  # 댓글 작성자 닉네임 포함
                'content': content,
                'timestamp': datetime.now().isoformat()
            }
            logger.info(f"📡 댓글 추가 브로드캐스트 시작: room={room}, layer_comment_id={layer_comment_id}, profile_image={profile_image}")
            await socketio_service.send_canvas_update(room, comment_update_data, skip_sid=None)
            logger.info(f"✅ 댓글 추가 브로드캐스트 완료: room={room}, layer_comment_id={layer_comment_id}")
            
            # 2. Redis 업데이트 (canvas_id, layer_id, profile_image 포함)
            thread_data_with_ids = {
                **comment_update_data,
                'canvas_id': canvas_id,
                'layer_id': layer_id,
                'profile_image': profile_image
            }
            logger.info(f"💾 Redis 업데이트 시작: layer_comment_id={layer_comment_id}, profile_image={profile_image}")
            await update_comment_thread_in_redis(sid, room, thread_data_with_ids)
            logger.info(f"✅ Redis 업데이트 완료: layer_comment_id={layer_comment_id}")
            
            # 3. Kafka로 전송 (프로필 이미지 포함, 비동기 MySQL 저장)
            import uuid
            message_id = str(uuid.uuid4())
            comment_update_data['_message_id'] = message_id  # 고유 메시지 ID 추가
            logger.info(f"📨 Kafka 전송 시작: event_type=comment_thread_added, layer_comment_id={layer_comment_id}, profile_image={profile_image}, message_id={message_id}")
            await send_comment_to_kafka(sid, room, comment_update_data, 'comment_thread_added')
            logger.info(f"✅ Kafka 전송 완료: layer_comment_id={layer_comment_id}, message_id={message_id}")
            
            logger.info(f"✅ 댓글 추가 요청 처리 완료: layer_comment_id={layer_comment_id}, user_id={user_id}")
            
        except Exception as e:
            logger.error(f"❌ 댓글 추가 실패: {e}")
            import traceback
            logger.error(traceback.format_exc())
            await sio.emit('error', {
                'message': f'댓글 추가 실패: {str(e)}',
                'timestamp': datetime.now().isoformat()
            }, room=sid)

@sio.event
async def canvas_comment_delete(sid, data):
    """말풍선 삭제 이벤트 (본인 레이어만)"""
    room = data.get('room')
    delete_data = data.get('delete_data', {})
    
    if room and delete_data:
        try:
            # 사용자 정보 확인
            user_info = socketio_service.connected_users.get(sid, {})
            user_id = user_info.get('user_id')
            
            if not user_id:
                logger.warning(f"⚠️ 사용자 ID 없음: sid={sid}")
                await sio.emit('error', {
                    'message': '인증이 필요합니다.',
                    'timestamp': datetime.now().isoformat()
                }, room=sid)
                return
            
            # 필수 데이터 확인
            layer_comment_id = delete_data.get('layer_comment_id')
            
            if not layer_comment_id:
                logger.warning(f"⚠️ layer_comment_id 없음: {delete_data}")
                await sio.emit('error', {
                    'message': 'layer_comment_id가 필요합니다.',
                    'timestamp': datetime.now().isoformat()
                }, room=sid)
                return
            
            logger.info(f"🗑️ 말풍선 삭제 요청: layer_comment_id={layer_comment_id}, user_id={user_id}")
            
            # 권한 확인: 본인 레이어의 말풍선만 삭제 가능
            try:
                from db.database import AsyncSessionLocal
                from models.canvas import CanvasLayerComment
                from sqlalchemy import select
                from sqlalchemy.orm import selectinload
                
                async with AsyncSessionLocal() as db:
                    # 레이어 관계를 미리 로드 (selectinload 사용)
                    comment_query = select(CanvasLayerComment).options(
                        selectinload(CanvasLayerComment.layer)
                    ).where(
                        CanvasLayerComment.layer_comment_id == int(layer_comment_id)
                    )
                    comment_result = await db.execute(comment_query)
                    comment = comment_result.scalar_one_or_none()
                    
                    if not comment:
                        logger.warning(f"⚠️ 말풍선을 찾을 수 없음: layer_comment_id={layer_comment_id}")
                        await sio.emit('error', {
                            'message': '말풍선을 찾을 수 없습니다.',
                            'timestamp': datetime.now().isoformat()
                        }, room=sid)
                        return
                    
                    # 말풍선 생성자 확인 (생성한 유저만 삭제 가능)
                    if comment.creator_id != user_id:
                        logger.warning(f"⚠️ 권한 없음: 말풍선 생성자={comment.creator_id}, 요청자={user_id}")
                        await sio.emit('error', {
                            'message': '본인이 만든 말풍선만 삭제할 수 있습니다.',
                            'timestamp': datetime.now().isoformat()
                        }, room=sid)
                        return
                    
                    logger.info(f"✅ 말풍선 삭제 권한 확인 완료: layer_comment_id={layer_comment_id}, user_id={user_id}")
                    
                    # 세션 내에서 canvas_id와 layer_id 가져오기
                    canvas_id = comment.layer.canvas_id
                    layer_id = comment.layer.canvas_layer_id
            
            except Exception as e:
                logger.error(f"❌ 말풍선 확인 실패: {e}")
                import traceback
                logger.error(traceback.format_exc())
                await sio.emit('error', {
                    'message': f'말풍선 확인 실패: {str(e)}',
                    'timestamp': datetime.now().isoformat()
                }, room=sid)
                return
            
            # 1. 즉시 브로드캐스트
            comment_update_data = {
                'action': 'comment_delete',
                'layer_comment_id': layer_comment_id,
                'canvas_id': canvas_id,  # 프론트엔드에서 필터링을 위해 추가
                'layer_id': layer_id  # 프론트엔드에서 필터링을 위해 추가
            }
            await socketio_service.send_canvas_update(room, comment_update_data, skip_sid=None)
            
            # 2. Redis에서 제거
            await delete_comment_from_redis(sid, room, layer_comment_id, canvas_id, layer_id)
            
            # 3. Kafka로 전송
            await send_comment_to_kafka(sid, room, {
                'layer_comment_id': layer_comment_id,
                'canvas_id': canvas_id
            }, 'comment_deleted')
            
            logger.info(f"✅ 말풍선 삭제 요청 처리 완료: layer_comment_id={layer_comment_id}, user_id={user_id}")
            
        except Exception as e:
            logger.error(f"❌ 말풍선 삭제 실패: {e}")
            import traceback
            logger.error(traceback.format_exc())
            await sio.emit('error', {
                'message': f'말풍선 삭제 실패: {str(e)}',
                'timestamp': datetime.now().isoformat()
            }, room=sid)

@sio.event
async def canvas_comment_thread_delete(sid, data):
    """댓글 삭제 이벤트"""
    room = data.get('room')
    delete_data = data.get('delete_data', {})
    
    if room and delete_data:
        try:
            # 사용자 정보 확인
            user_info = socketio_service.connected_users.get(sid, {})
            user_id = user_info.get('user_id')
            
            if not user_id:
                logger.warning(f"⚠️ 사용자 ID 없음: sid={sid}")
                await sio.emit('error', {
                    'message': '인증이 필요합니다.',
                    'timestamp': datetime.now().isoformat()
                }, room=sid)
                return
            
            # 필수 데이터 확인
            layer_comment_id = delete_data.get('layer_comment_id')
            thread_id = delete_data.get('thread_id')
            
            if not all([layer_comment_id, thread_id]):
                logger.warning(f"⚠️ 필수 데이터 누락: {delete_data}")
                await sio.emit('error', {
                    'message': 'layer_comment_id와 thread_id가 필요합니다.',
                    'timestamp': datetime.now().isoformat()
                }, room=sid)
                return
            
            logger.info(f"🗑️ 댓글 삭제 요청: layer_comment_id={layer_comment_id}, thread_id={thread_id}, user_id={user_id}")
            
            # 말풍선 및 댓글 확인
            try:
                from db.database import AsyncSessionLocal
                from models.canvas import CanvasLayerComment, CanvasCommentThread
                from sqlalchemy import select, func
                from sqlalchemy.orm import selectinload
                
                async with AsyncSessionLocal() as db:
                    # 말풍선과 댓글들, 레이어를 함께 조회 (selectinload로 관계 로딩)
                    comment_query = select(CanvasLayerComment).options(
                        selectinload(CanvasLayerComment.threads),
                        selectinload(CanvasLayerComment.layer)  # 레이어도 미리 로드
                    ).where(
                        CanvasLayerComment.layer_comment_id == int(layer_comment_id)
                    )
                    comment_result = await db.execute(comment_query)
                    comment = comment_result.scalar_one_or_none()
                    
                    if not comment:
                        logger.warning(f"⚠️ 말풍선을 찾을 수 없음: layer_comment_id={layer_comment_id}")
                        await sio.emit('error', {
                            'message': '말풍선을 찾을 수 없습니다.',
                            'timestamp': datetime.now().isoformat()
                        }, room=sid)
                        return
                    
                    # 세션 내에서 canvas_id와 layer_id 가져오기
                    canvas_id = comment.layer.canvas_id
                    layer_id = comment.layer.canvas_layer_id
                    
                    # 삭제할 댓글 찾기
                    thread_to_delete = None
                    for thread in comment.threads:
                        if thread.thread_id == int(thread_id):
                            thread_to_delete = thread
                            break
                    
                    if not thread_to_delete:
                        logger.warning(f"⚠️ 댓글을 찾을 수 없음: thread_id={thread_id}")
                        await sio.emit('error', {
                            'message': '댓글을 찾을 수 없습니다.',
                            'timestamp': datetime.now().isoformat()
                        }, room=sid)
                        return
                    
                    # 권한 확인: 댓글 생성자만 삭제 가능
                    if thread_to_delete.user_id != user_id:
                        logger.warning(f"⚠️ 권한 없음: 댓글 생성자={thread_to_delete.user_id}, 요청자={user_id}")
                        await sio.emit('error', {
                            'message': '본인이 작성한 댓글만 삭제할 수 있습니다.',
                            'timestamp': datetime.now().isoformat()
                        }, room=sid)
                        return
                    
                    # 댓글 삭제: 해당 댓글만 삭제 (말풍선은 유지)
                    # 변경: 첫 번째 댓글 삭제 시에도 말풍선은 유지하고 댓글만 삭제
                    logger.info(f"🗑️ 댓글 삭제 처리: thread_id={thread_id}")
                    
                    # 1. 즉시 브로드캐스트 (댓글 삭제)
                    comment_update_data = {
                        'action': 'comment_thread_delete',
                        'layer_comment_id': layer_comment_id,
                        'thread_id': thread_id,
                        'canvas_id': canvas_id,
                        'layer_id': layer_id
                    }
                    await socketio_service.send_canvas_update(room, comment_update_data, skip_sid=None)
                    
                    # 2. Redis에서 댓글 제거 (나중에 구현)
                    # await delete_comment_thread_from_redis(sid, room, layer_comment_id, thread_id)
                    
                    # 3. Kafka로 전송 (댓글 삭제)
                    await send_comment_to_kafka(sid, room, {
                        'layer_comment_id': layer_comment_id,
                        'thread_id': thread_id,
                        'canvas_id': canvas_id
                    }, 'comment_thread_deleted')
                    
                    logger.info(f"✅ 댓글 삭제 처리 완료: thread_id={thread_id}")
            
            except Exception as e:
                logger.error(f"❌ 댓글 확인 실패: {e}")
                import traceback
                logger.error(traceback.format_exc())
                await sio.emit('error', {
                    'message': f'댓글 확인 실패: {str(e)}',
                    'timestamp': datetime.now().isoformat()
                }, room=sid)
                return
            
        except Exception as e:
            logger.error(f"❌ 댓글 삭제 실패: {e}")
            import traceback
            logger.error(traceback.format_exc())
            await sio.emit('error', {
                'message': f'댓글 삭제 실패: {str(e)}',
                'timestamp': datetime.now().isoformat()
            }, room=sid)

@sio.event
async def canvas_comment_thread_update(sid, data):
    """댓글 수정 이벤트"""
    room = data.get('room')
    update_data = data.get('update_data', {})
    
    if room and update_data:
        try:
            # 사용자 정보 확인
            user_info = socketio_service.connected_users.get(sid, {})
            user_id = user_info.get('user_id')
            
            if not user_id:
                logger.warning(f"⚠️ 사용자 ID 없음: sid={sid}")
                await sio.emit('error', {
                    'message': '인증이 필요합니다.',
                    'timestamp': datetime.now().isoformat()
                }, room=sid)
                return
            
            # 필수 데이터 확인
            layer_comment_id = update_data.get('layer_comment_id')
            thread_id = update_data.get('thread_id')
            new_content = update_data.get('new_content')
            
            if not all([layer_comment_id, thread_id, new_content]):
                logger.warning(f"⚠️ 필수 데이터 누락: {update_data}")
                await sio.emit('error', {
                    'message': 'layer_comment_id, thread_id, new_content가 필요합니다.',
                    'timestamp': datetime.now().isoformat()
                }, room=sid)
                return
            
            logger.info(f"✏️ 댓글 수정 요청: layer_comment_id={layer_comment_id}, thread_id={thread_id}, user_id={user_id}")
            
            # 말풍선 및 댓글 확인
            try:
                from db.database import AsyncSessionLocal
                from models.canvas import CanvasLayerComment, CanvasCommentThread
                from sqlalchemy import select
                from sqlalchemy.orm import selectinload
                
                async with AsyncSessionLocal() as db:
                    # 말풍선과 댓글들, 레이어를 함께 조회
                    comment_query = select(CanvasLayerComment).options(
                        selectinload(CanvasLayerComment.threads),
                        selectinload(CanvasLayerComment.layer)
                    ).where(
                        CanvasLayerComment.layer_comment_id == int(layer_comment_id)
                    )
                    comment_result = await db.execute(comment_query)
                    comment = comment_result.scalar_one_or_none()
                    
                    if not comment:
                        logger.warning(f"⚠️ 말풍선을 찾을 수 없음: layer_comment_id={layer_comment_id}")
                        await sio.emit('error', {
                            'message': '말풍선을 찾을 수 없습니다.',
                            'timestamp': datetime.now().isoformat()
                        }, room=sid)
                        return
                    
                    # 세션 내에서 canvas_id와 layer_id 가져오기
                    canvas_id = comment.layer.canvas_id
                    layer_id = comment.layer.canvas_layer_id
                    
                    # 수정할 댓글 찾기
                    thread_to_update = None
                    for thread in comment.threads:
                        if thread.thread_id == int(thread_id):
                            thread_to_update = thread
                            break
                    
                    if not thread_to_update:
                        logger.warning(f"⚠️ 댓글을 찾을 수 없음: thread_id={thread_id}")
                        await sio.emit('error', {
                            'message': '댓글을 찾을 수 없습니다.',
                            'timestamp': datetime.now().isoformat()
                        }, room=sid)
                        return
                    
                    # 권한 확인: 댓글 작성자만 수정 가능
                    if thread_to_update.user_id != user_id:
                        logger.warning(f"⚠️ 권한 없음: 댓글 작성자={thread_to_update.user_id}, 요청자={user_id}")
                        await sio.emit('error', {
                            'message': '본인이 작성한 댓글만 수정할 수 있습니다.',
                            'timestamp': datetime.now().isoformat()
                        }, room=sid)
                        return
                    
                    # 사용자 정보 조회 (프로필 이미지, 닉네임)
                    from models.user import User
                    user_query = select(User).where(User.user_id == user_id)
                    user_result = await db.execute(user_query)
                    user = user_result.scalar_one_or_none()
                    profile_image = user.profile_image if user else None
                    nickname = user.nickname or user.name if user else f"사용자 {user_id}"
            
            except Exception as e:
                logger.error(f"❌ 댓글 확인 실패: {e}")
                import traceback
                logger.error(traceback.format_exc())
                await sio.emit('error', {
                    'message': f'댓글 확인 실패: {str(e)}',
                    'timestamp': datetime.now().isoformat()
                }, room=sid)
                return
            
            # 댓글 수정 처리
            logger.info(f"✏️ 댓글 수정 처리: thread_id={thread_id}")
            
            # 1. 즉시 브로드캐스트 (댓글 수정)
            comment_update_data = {
                'action': 'comment_thread_update',
                'layer_comment_id': layer_comment_id,
                'thread_id': thread_id,
                'new_content': new_content,
                'canvas_id': canvas_id,
                'layer_id': layer_id,
                'user_id': user_id,
                'profile_image': profile_image,
                'nickname': nickname,
                'timestamp': datetime.now().isoformat()
            }
            await socketio_service.send_canvas_update(room, comment_update_data, skip_sid=None)
            
            # 2. Redis에서 댓글 업데이트
            thread_data_with_ids = {
                **comment_update_data,
                'canvas_id': canvas_id,
                'layer_id': layer_id,
                'content': new_content,  # Redis에는 content로 저장
                'profile_image': profile_image
            }
            logger.info(f"💾 Redis 업데이트 시작: layer_comment_id={layer_comment_id}, thread_id={thread_id}")
            await update_comment_thread_in_redis(sid, room, thread_data_with_ids)
            logger.info(f"✅ Redis 업데이트 완료: layer_comment_id={layer_comment_id}")
            
            # 3. Kafka로 전송 (댓글 수정)
            logger.info(f"📨 Kafka 전송 시작: layer_comment_id={layer_comment_id}, thread_id={thread_id}, new_content={new_content[:50]}...")
            await send_comment_to_kafka(sid, room, {
                'layer_comment_id': layer_comment_id,
                'thread_id': thread_id,
                'new_content': new_content,
                'canvas_id': canvas_id
            }, 'comment_thread_updated')
            
            logger.info(f"✅ 댓글 수정 처리 완료 (Kafka 전송 완료): thread_id={thread_id}, layer_comment_id={layer_comment_id}")
            
        except Exception as e:
            logger.error(f"❌ 댓글 수정 실패: {e}")
            import traceback
            logger.error(traceback.format_exc())
            await sio.emit('error', {
                'message': f'댓글 수정 실패: {str(e)}',
                'timestamp': datetime.now().isoformat()
            }, room=sid)

@sio.event
async def canvas_comment_move(sid, data):
    """말풍선 위치 이동 이벤트"""
    room = data.get('room')
    move_data = data.get('move_data', {})
    
    if room and move_data:
        try:
            # 사용자 정보 가져오기
            user_info = socketio_service.connected_users.get(sid, {})
            user_id = user_info.get('user_id')
            
            if not user_id:
                logger.warning(f"⚠️ 사용자 ID 없음: sid={sid}, 이동 요청 무시")
                await sio.emit('error', {
                    'message': '인증이 필요합니다.',
                    'timestamp': datetime.now().isoformat()
                }, room=sid)
                return
            
            # 이동할 말풍선 정보 추출
            canvas_id = move_data.get('canvas_id')
            layer_id = move_data.get('layer_id')
            layer_comment_id = move_data.get('layer_comment_id')
            new_x = move_data.get('new_x')
            new_y = move_data.get('new_y')
            
            if not all([canvas_id, layer_id, layer_comment_id, new_x is not None, new_y is not None]):
                logger.warning(f"⚠️ 이동 정보 불완전: canvas_id={canvas_id}, layer_id={layer_id}, layer_comment_id={layer_comment_id}, new_x={new_x}, new_y={new_y}")
                await sio.emit('error', {
                    'message': '이동할 말풍선 정보가 불완전합니다.',
                    'timestamp': datetime.now().isoformat()
                }, room=sid)
                return
            
            logger.info(f"💬 말풍선 이동 요청: canvas_id={canvas_id}, layer_id={layer_id}, layer_comment_id={layer_comment_id}, new_x={new_x}, new_y={new_y}, user_id={user_id}")
            
            # 보안 검증: 말풍선 생성자 확인 (본인이 생성한 말풍선만 이동 가능)
            # ⚠️ 중요: 권한 체크 실패 시 반드시 return하여 이후 로직 실행 방지
            comment_creator_id = None
            try:
                from db.database import AsyncSessionLocal
                from models.canvas import CanvasLayerComment
                from sqlalchemy import select
                
                async with AsyncSessionLocal() as db:
                    # canvas_id와 layer_id, layer_comment_id 모두 확인
                    comment_query = select(CanvasLayerComment).where(
                        CanvasLayerComment.layer_comment_id == int(layer_comment_id),
                        CanvasLayerComment.canvas_layer_id == int(layer_id)
                    )
                    comment_result = await db.execute(comment_query)
                    comment = comment_result.scalar_one_or_none()
                    
                    if not comment:
                        logger.warning(f"⚠️ 말풍선을 찾을 수 없음: layer_comment_id={layer_comment_id}, layer_id={layer_id}, canvas_id={canvas_id}, user_id={user_id}")
                        await sio.emit('error', {
                            'message': f'유효하지 않은 말풍선 ID입니다. (layer_comment_id={layer_comment_id}, layer_id={layer_id})',
                            'timestamp': datetime.now().isoformat()
                        }, room=sid)
                        return  # 반드시 return하여 이후 로직 실행 방지
                    
                    comment_creator_id = comment.creator_id
                    
                    # 본인이 생성한 말풍선인지 확인
                    if comment.creator_id != user_id:
                        logger.warning(f"⚠️ 권한 없음: 말풍선 생성자={comment.creator_id}, 요청자={user_id}, layer_comment_id={layer_comment_id}, layer_id={layer_id}, canvas_id={canvas_id}")
                        await sio.emit('error', {
                            'message': '본인이 생성한 말풍선만 이동할 수 있습니다.',
                            'timestamp': datetime.now().isoformat()
                        }, room=sid)
                        return  # 반드시 return하여 이후 로직 실행 방지
                    
                    logger.info(f"✅ 말풍선 생성자 확인 완료: layer_comment_id={layer_comment_id}, canvas_id={canvas_id}, creator={comment.creator_id}, requester={user_id}")
            
            except Exception as e:
                logger.error(f"❌ 말풍선 생성자 확인 실패: {e}")
                import traceback
                logger.error(traceback.format_exc())
                await sio.emit('error', {
                    'message': f'이동 권한 확인 실패: {str(e)}',
                    'timestamp': datetime.now().isoformat()
                }, room=sid)
                return  # 반드시 return하여 이후 로직 실행 방지
            
            # 추가 안전장치: 권한 체크가 실패했을 경우를 대비한 이중 체크
            if comment_creator_id is None or comment_creator_id != user_id:
                logger.error(f"❌ 권한 체크 실패 (이중 체크): comment_creator_id={comment_creator_id}, user_id={user_id}, layer_comment_id={layer_comment_id}, layer_id={layer_id}, canvas_id={canvas_id}")
                await sio.emit('error', {
                    'message': '이동 권한이 없습니다.',
                    'timestamp': datetime.now().isoformat()
                }, room=sid)
                return  # 반드시 return하여 이후 로직 실행 방지
            
            
            # 1. 즉시 브로드캐스트 (실시간성)
            broadcast_data = {
                'action': 'comment_move',
                'canvas_id': canvas_id,
                'layer_id': layer_id,
                'layer_comment_id': layer_comment_id,
                'new_x': new_x,
                'new_y': new_y
            }
            
            await socketio_service.send_canvas_update(room, broadcast_data, skip_sid=None)  # 모든 사용자에게 전송 (전송자 포함)
            
            # 2. Redis에서 위치 업데이트 (실패해도 계속 진행 - DB 업데이트가 중요)
            from redis_service import get_redis_service
            redis_service = get_redis_service()
            redis_updated = await redis_service.update_canvas_comment_position(
                canvas_id, layer_id, layer_comment_id, new_x, new_y
            )
            if not redis_updated:
                logger.warning(f"⚠️ Redis에서 말풍선을 찾을 수 없음 (이미 삭제되었거나 아직 저장 안됨): canvas_id={canvas_id}, layer_id={layer_id}, layer_comment_id={layer_comment_id}")
                # Redis 업데이트 실패는 무시하고 계속 진행 (MySQL 업데이트가 중요)
            
            # 3. Kafka로 전송 (MySQL 업데이트용 - chat-consumer가 처리)
            from services.kafka_service import get_kafka_service
            kafka_service = get_kafka_service()
            
            kafka_message = {
                "layer_id": layer_id,
                "user_id": user_id,
                "project_id": int(room),
                "layer_comment_id": layer_comment_id,
                "new_x": new_x,
                "new_y": new_y
            }
            
            success = kafka_service.send_canvas_event(
                event_type="canvas_comment_moved",
                canvas_id=str(canvas_id),
                data=kafka_message
            )
            
            if success:
                logger.info(f"✅ 말풍선 이동 완료: canvas_id={canvas_id}, layer_id={layer_id}, layer_comment_id={layer_comment_id}, new_x={new_x}, new_y={new_y}, user_id={user_id}")
            else:
                logger.warning(f"⚠️ 말풍선 이동 Kafka 전송 실패: canvas_id={canvas_id}, layer_comment_id={layer_comment_id}")
            
        except Exception as e:
            logger.error(f"❌ 말풍선 이동 실패: {e}")
            import traceback
            logger.error(traceback.format_exc())
            await sio.emit('error', {
                'message': f'말풍선 이동 실패: {str(e)}',
                'timestamp': datetime.now().isoformat()
            }, room=sid)

# 말풍선 관련 Redis/Kafka 함수들
async def save_comment_to_redis(sid: str, room: str, comment_data: Dict):
    """말풍선 데이터를 Redis에 저장"""
    try:
        from redis_service import get_redis_service
        redis_service = get_redis_service()
        
        if not redis_service or not redis_service.redis_client:
            logger.warning("⚠️ Redis가 없어서 말풍선 저장 건너뜀")
            return
        
        canvas_id = comment_data.get('canvas_id')
        layer_id = comment_data.get('layer_id')
        layer_comment_id = comment_data.get('layer_comment_id')
        
        if not canvas_id or not layer_id:
            logger.warning(f"⚠️ canvas_id 또는 layer_id 없음: {comment_data}, Redis 저장 건너뜀")
            return
        
        logger.debug(f"🔍 Redis 저장 시도: canvas_id={canvas_id}, layer_id={layer_id}, layer_comment_id={layer_comment_id}")
        
        # Redis에 저장
        await redis_service.add_canvas_comment_to_cache(
            canvas_id=int(canvas_id),
            layer_id=int(layer_id),
            comment=comment_data
        )
        
        logger.info(f"✅ 말풍선 Redis 저장 완료: canvas_id={canvas_id}, layer_id={layer_id}, layer_comment_id={layer_comment_id}")
        
        # 저장 확인 (디버깅용)
        try:
            saved_comments = await redis_service.get_canvas_comments(int(canvas_id), int(layer_id))
            if saved_comments:
                found = any(c.get('layer_comment_id') == layer_comment_id for c in saved_comments)
                if found:
                    logger.debug(f"✅ Redis 저장 확인됨: layer_comment_id={layer_comment_id} (총 {len(saved_comments)}개 말풍선)")
                else:
                    logger.warning(f"⚠️ Redis 저장 후 확인 실패: layer_comment_id={layer_comment_id}를 찾을 수 없음")
        except Exception as verify_error:
            logger.debug(f"🔍 Redis 저장 확인 건너뜀: {verify_error}")
            
    except Exception as e:
        logger.error(f"❌ 말풍선 Redis 저장 실패: {e}")
        import traceback
        logger.error(traceback.format_exc())
        # Redis 실패는 치명적이지 않으므로 계속 진행

async def update_comment_thread_in_redis(sid: str, room: str, thread_data: Dict):
    """말풍선 쓰레드를 Redis에 업데이트"""
    try:
        from redis_service import get_redis_service
        redis_service = get_redis_service()
        
        if not redis_service or not redis_service.redis_client:
            logger.warning("⚠️ Redis가 없어서 댓글 저장 건너뜀")
            return
        
        layer_comment_id = thread_data.get('layer_comment_id')
        canvas_id = thread_data.get('canvas_id')
        layer_id = thread_data.get('layer_id')
        
        if not all([layer_comment_id, canvas_id, layer_id]):
            logger.warning(f"⚠️ 필수 데이터 없음: layer_comment_id={layer_comment_id}, canvas_id={canvas_id}, layer_id={layer_id}, Redis 저장 건너뜀")
            return
        
        # Redis에 댓글 추가
        await redis_service.add_comment_thread_to_cache(
            canvas_id=int(canvas_id),
            layer_id=int(layer_id),
            layer_comment_id=int(layer_comment_id),
            thread=thread_data
        )
        
        logger.debug(f"✅ 말풍선 댓글 Redis 저장 완료: layer_comment_id={layer_comment_id}")
    
    except Exception as e:
        logger.error(f"❌ 말풍선 댓글 Redis 저장 실패: {e}")
        import traceback
        logger.error(traceback.format_exc())
        # Redis 실패는 치명적이지 않으므로 계속 진행

async def delete_comment_from_redis(sid: str, room: str, layer_comment_id: int, canvas_id: int = None, layer_id: int = None):
    """Redis에서 말풍선 제거"""
    try:
        from redis_service import get_redis_service
        redis_service = get_redis_service()
        
        if not redis_service or not redis_service.redis_client:
            logger.warning("⚠️ Redis가 없어서 말풍선 삭제 건너뜀")
            return
        
        # canvas_id와 layer_id가 제공되지 않은 경우에만 DB 조회
        if canvas_id is None or layer_id is None:
            try:
                from db.database import AsyncSessionLocal
                from models.canvas import CanvasLayerComment
                from sqlalchemy import select
                from sqlalchemy.orm import selectinload
                
                async with AsyncSessionLocal() as db:
                    comment_query = select(CanvasLayerComment).options(
                        selectinload(CanvasLayerComment.layer)
                    ).where(
                        CanvasLayerComment.layer_comment_id == int(layer_comment_id)
                    )
                    comment_result = await db.execute(comment_query)
                    comment = comment_result.scalar_one_or_none()
                    
                    if not comment:
                        logger.warning(f"⚠️ 말풍선을 찾을 수 없음: layer_comment_id={layer_comment_id}, Redis 삭제 건너뜀")
                        return
                    
                    canvas_id = comment.layer.canvas_id
                    layer_id = comment.layer.canvas_layer_id
            
            except Exception as db_error:
                logger.error(f"❌ 말풍선 조회 실패 (Redis 삭제 건너뜀): {db_error}")
                return
        
        # Redis에서 제거
        deleted = await redis_service.remove_canvas_comment(
            canvas_id=int(canvas_id),
            layer_id=int(layer_id),
            layer_comment_id=int(layer_comment_id)
        )
        
        if deleted:
            logger.debug(f"✅ 말풍선 Redis 삭제 완료: layer_comment_id={layer_comment_id}")
        else:
            logger.debug(f"⚠️ Redis에서 말풍선을 찾을 수 없음 (이미 삭제되었거나 아직 저장 안됨): layer_comment_id={layer_comment_id}")
    
    except Exception as e:
        logger.error(f"❌ 말풍선 Redis 삭제 실패: {e}")
        import traceback
        logger.error(traceback.format_exc())
        # Redis 실패는 치명적이지 않으므로 계속 진행

async def send_comment_to_kafka(sid: str, room: str, comment_data: Dict, event_type: str):
    """말풍선 이벤트를 Kafka로 전송"""
    try:
        # 사용자 정보 가져오기
        user_info = socketio_service.connected_users.get(sid, {})
        user_id = user_info.get('user_id')
        
        if not user_id:
            logger.warning(f"⚠️ 사용자 ID 없음: sid={sid}, Kafka 전송 건너뜀")
            return
        
        # Kafka 서비스 사용
        from services.kafka_service import get_kafka_service
        kafka_service = get_kafka_service()
        
        # comment_data에서 필수 정보 추출
        canvas_id = comment_data.get('canvas_id')
        layer_id = comment_data.get('layer_id')
        
        if not canvas_id:
            logger.warning(f"⚠️ canvas_id 없음: comment_data={comment_data}, Kafka 전송 건너뜀")
            return
        
        # 이벤트 타입별로 데이터 구성
        if event_type == 'comment_created':
            # 말풍선 생성: layer_comment_id, thread_id는 이미 Redis에서 생성되어 확정됨
            layer_comment_id = comment_data.get('layer_comment_id')
            thread_id = comment_data.get('thread_id')  # 첫 번째 댓글의 thread_id
            if not layer_comment_id:
                logger.warning(f"⚠️ layer_comment_id가 없음: {comment_data}, Kafka 전송 건너뜀")
                return
            
            if not thread_id:
                logger.warning(f"⚠️ thread_id가 없음: {comment_data}, Kafka 전송 건너뜀")
                return
            
            profile_image = comment_data.get('profile_image')
            kafka_message = {
                "layer_id": layer_id,
                "user_id": user_id,
                "project_id": int(room),
                "layer_comment_id": layer_comment_id,
                "thread_id": thread_id,  # 첫 번째 댓글의 thread_id 포함
                "x": comment_data.get('x'),
                "y": comment_data.get('y'),
                "creator_id": comment_data.get('creator_id', user_id),
                "profile_image": profile_image,  # 프로필 이미지 포함 (MySQL 저장용)
                "content": comment_data.get('content'),  # 첫 댓글 내용
                "timestamp": comment_data.get('timestamp')
            }
            logger.debug(f"📨 Kafka 메시지 구성: thread_id={thread_id}, profile_image={profile_image}")
            
        elif event_type == 'comment_thread_added':
            # 댓글 추가: _message_id, thread_id 포함
            _message_id = comment_data.get('_message_id')  # 고유 메시지 ID 추출
            thread_id = comment_data.get('thread_id')  # Redis에서 생성한 thread_id
            logger.debug(f"📨 Kafka 메시지 구성: _message_id={_message_id}, thread_id={thread_id}")
            # 댓글 추가: 기존 말풍선에 댓글 추가
            layer_comment_id = comment_data.get('layer_comment_id')
            if not layer_comment_id:
                logger.warning(f"⚠️ layer_comment_id가 없음: {comment_data}, Kafka 전송 건너뜀")
                return
            
            if not thread_id:
                logger.warning(f"⚠️ thread_id가 없음: {comment_data}, Kafka 전송 건너뜀")
                return
            
            profile_image = comment_data.get('profile_image')
            kafka_message = {
                "thread_id": thread_id,  # Redis에서 생성한 thread_id 포함
                "layer_comment_id": layer_comment_id,
                "user_id": user_id,
                "project_id": int(room),
                "profile_image": profile_image,  # 프로필 이미지 포함 (MySQL 저장용)
                "content": comment_data.get('content'),
                "timestamp": comment_data.get('timestamp'),
                "_message_id": _message_id  # 고유 메시지 ID 포함 (중복 추적용)
            }
            logger.debug(f"📨 Kafka 메시지 구성 (댓글 추가): thread_id={thread_id}, profile_image={profile_image}, _message_id={_message_id}")
            
        elif event_type == 'comment_deleted':
            # 말풍선 삭제
            layer_comment_id = comment_data.get('layer_comment_id')
            if not layer_comment_id:
                logger.warning(f"⚠️ layer_comment_id가 없음: {comment_data}, Kafka 전송 건너뜀")
                return
            
            kafka_message = {
                "layer_comment_id": layer_comment_id,
                "user_id": user_id,
                "project_id": int(room)
            }
            
        elif event_type == 'comment_thread_deleted':
            # 댓글 삭제
            layer_comment_id = comment_data.get('layer_comment_id')
            thread_id = comment_data.get('thread_id')
            if not all([layer_comment_id, thread_id]):
                logger.warning(f"⚠️ layer_comment_id 또는 thread_id가 없음: {comment_data}, Kafka 전송 건너뜀")
                return
            
            kafka_message = {
                "layer_comment_id": layer_comment_id,
                "thread_id": thread_id,
                "user_id": user_id,
                "project_id": int(room)
            }
            
        elif event_type == 'comment_thread_updated':
            # 댓글 수정
            layer_comment_id = comment_data.get('layer_comment_id')
            thread_id = comment_data.get('thread_id')
            new_content = comment_data.get('new_content')
            if not all([layer_comment_id, thread_id, new_content]):
                logger.warning(f"⚠️ layer_comment_id, thread_id, new_content가 없음: {comment_data}, Kafka 전송 건너뜀")
                return
            
            kafka_message = {
                "layer_comment_id": layer_comment_id,
                "thread_id": thread_id,
                "user_id": user_id,
                "new_content": new_content,
                "project_id": int(room)
            }
            
        else:
            logger.warning(f"⚠️ 지원하지 않는 이벤트 타입: {event_type}, Kafka 전송 건너뜀")
            return
        
        # Kafka로 전송
        success = kafka_service.send_canvas_event(
            event_type=event_type,
            canvas_id=str(canvas_id),
            data=kafka_message
        )
        
        if success:
            logger.info(f"✅ 말풍선 이벤트 Kafka 전송 완료: event_type={event_type}, canvas_id={canvas_id}, layer_comment_id={comment_data.get('layer_comment_id')}")
        else:
            logger.warning(f"⚠️ 말풍선 이벤트 Kafka 전송 실패: event_type={event_type}, canvas_id={canvas_id}")
            
    except Exception as e:
        logger.error(f"❌ 말풍선 이벤트 Kafka 전송 실패: {e}")
        import traceback
        logger.error(traceback.format_exc())
        # Kafka 실패는 치명적이지 않으므로 계속 진행 (Redis와 브로드캐스트는 완료됨)

async def handle_text_message(sid: str, room: str, message_data: Dict):
    """텍스트 메시지 처리 (Redis + MySQL 저장)"""
    import uuid
    handle_id = str(uuid.uuid4())[:8]
    logger.info(f"📝 [handle_text_message 시작] handle_id={handle_id}, sid={sid}, room={room}")
    
    try:
        # 사용자 정보 가져오기
        user_info = socketio_service.connected_users.get(sid, {})
        user_id = user_info.get('user_id')
        
        # JWT 인증 검증
        if not user_id:
            logger.error(f"❌ [handle_id={handle_id}] 사용자 ID 없음 (JWT 인증 실패): {sid}")
            await sio.emit('error', {
                'message': '인증이 필요합니다. JWT 토큰을 확인해주세요.',
                'timestamp': datetime.now().isoformat()
            }, room=sid)
            return
        
        # 인증 상태 확인
        if not user_info.get('authenticated', False):
            logger.warning(f"⚠️ [handle_id={handle_id}] 인증되지 않은 사용자: sid={sid}, user_id={user_id}")
            await sio.emit('error', {
                'message': '인증이 필요합니다.',
                'timestamp': datetime.now().isoformat()
            }, room=sid)
            return
        
        # 보안: 토큰의 user_id가 실제 메시지를 보낼 사용자와 일치하는지 확인
        # (이미 join_room에서 검증했지만, 추가 보안)
        logger.info(f"🔒 [handle_id={handle_id}] 메시지 전송 보안 검증: user_id={user_id}, sid={sid}")
        
        project_id = int(room)
        content = message_data.get('content')
        logger.info(f"📝 [handle_id={handle_id}] 메시지 데이터 추출: project_id={project_id}, content={content[:30]}...")
        
        # 사용자 상세 정보 조회
        user_detail = await get_user_detail(user_id)
        
        # 텍스트 분류
        try:
            classification_result = classification(content)
            prob = classification_result[0]
            result = classification_result[1]
            # numpy array를 Python float로 변환
            if hasattr(classification_result, 'item'):
                prob = classification_result.item()
            elif isinstance(classification_result, (list, tuple)):
                prob = float(classification_result[0]) if classification_result else 0.0
            else:
                prob = float(classification_result)
            #isSchedule = bool(prob > 0.9)
            isSchedule = bool(result == 1)
        except Exception as e:
            logger.warning(f"⚠️ [handle_id={handle_id}] 텍스트 분류 실패: {e}, 기본값 False 사용")
            isSchedule = False
            logger.info(f"🤖 [handle_id={handle_id}] AI 모델 분류 실패로 기본값 사용: isSchedule={isSchedule}")
        # 프론트엔드 API 명세서에 맞춘 메시지 데이터 구성
        # 프론트엔드 수신 형식: socket.on("chat_message", (data) => { ... })
        # data에 message_type, content, user_info 포함
        enhanced_message_data = {
            'message_type': 'TEXT',
            'content': content,
            'user_id': user_id,
            'user_info': user_detail,
            'project_id': project_id,  # 채팅방 목록 업데이트용
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'isSchedule': isSchedule
        }
        
        # try:
        #     is_schedule = await check_schedule_message(content)
        #     enhanced_message_data['isSchedule'] = is_schedule
        # except Exception as e:
        #     logger.error(f"❌ AI 모델 호출 실패: {e}")
        #     pass
        
        
        
        # 1. 즉시 브로드캐스트 (실시간성)
        logger.info(f"📤 [handle_id={handle_id}] 브로드캐스트 시작")
        await socketio_service.send_message(room, enhanced_message_data, skip_sid=sid)
        logger.info(f"📤 [handle_id={handle_id}] 브로드캐스트 완료")
        
        # 2. Redis에서 message_id 생성 (MySQL 저장 전, 중복 저장 방지용)
        logger.info(f"🆔 [handle_id={handle_id}] message_id 생성 시작")
        message_id = await generate_message_id()
        logger.info(f"🆔 [handle_id={handle_id}] message_id 생성 완료: message_id={message_id}")
        
        # 3. Redis에 먼저 저장 (빠른 응답을 위해, message_id 포함)
        logger.info(f"💾 [handle_id={handle_id}] Redis 저장 시작: message_id={message_id}")
        await save_message_to_redis(project_id, user_id, content, MessageType.TEXT, isSchedule=isSchedule)
        logger.info(f"💾 [handle_id={handle_id}] Redis 저장 완료")
        
        # 4. 읽지 않은 메시지 개수 증가 (메시지 전송자 제외한 모든 멤버)
        logger.info(f"📊 [handle_id={handle_id}] 읽지 않은 메시지 개수 증가 시작")
        await increment_unread_count_for_members(project_id, user_id)
        logger.info(f"📊 [handle_id={handle_id}] 읽지 않은 메시지 개수 증가 완료")
        
        # 5. Kafka로 전송 (chat-consumer에서 MySQL 저장, message_id 포함)
        logger.info(f"📨 [handle_id={handle_id}] Kafka 전송 시작: user_id={user_id}, project_id={project_id}, message_id={message_id}, content={content[:30]}...")
        logger.info(f"📨 [handle_id={handle_id}] ⭐ isSchedule 값 확인: isSchedule={isSchedule}, type={type(isSchedule)}, bool(isSchedule)={bool(isSchedule)}")
        logger.info(f"📨 [handle_id={handle_id}] Kafka 전송 metadata: message_id={message_id}, isSchedule={isSchedule}, type={type(isSchedule)}")
        try:
            await send_message_to_kafka(user_id, project_id, content, MessageType.TEXT, extra={"message_id": message_id, "isSchedule": isSchedule})
            logger.info(f"📨 [handle_id={handle_id}] ✅ Kafka 전송 완료 (isSchedule={isSchedule} 포함)")
        except Exception as kafka_error:
            logger.error(f"❌ [handle_id={handle_id}] Kafka 전송 실패: {kafka_error}")
            # Kafka 전송 실패는 치명적이지 않으므로 계속 진행 (이미 브로드캐스트와 Redis 저장은 완료됨)
        
        logger.info(f"✅ [handle_text_message 완료] handle_id={handle_id}, user_id={user_id}, project_id={project_id}, content={content[:30]}...")
        
    except Exception as e:
        logger.error(f"❌ [handle_text_message 실패] handle_id={handle_id if 'handle_id' in locals() else 'unknown'}, error={e}")
        import traceback
        logger.error(traceback.format_exc())
        await sio.emit('error', {
            'message': f'메시지 처리 오류: {str(e)}',
            'timestamp': datetime.now().isoformat()
        }, room=sid)

async def handle_image_message(sid: str, room: str, message_data: Dict):
    """
    이미지 메시지 처리 (간소화된 구조)
    
    플로우:
    1. media-producer 직접 호출 (동기) → media_id, file_url 받음
    2. Redis에서 message_id 생성 (MySQL 저장 전, 중복 저장 방지용)
    3. 직접 MySQL 저장 (Message, MediaFile, CanvasRoom, CanvasLayer)
    4. Socket.IO로 프론트에 즉시 브로드캐스트
    """
    try:
        # 사용자 정보 가져오기
        user_info = socketio_service.connected_users.get(sid, {})
        user_id = user_info.get('user_id')
        
        # JWT 인증 검증
        if not user_id:
            logger.error(f"❌ 사용자 ID 없음 (JWT 인증 실패): {sid}")
            await sio.emit('image_error', {
                'message': '인증이 필요합니다. JWT 토큰을 확인해주세요.',
                'timestamp': datetime.now().isoformat()
            }, room=sid)
            return
        
        # 인증 상태 확인
        if not user_info.get('authenticated', False):
            logger.warning(f"⚠️ 인증되지 않은 사용자: sid={sid}, user_id={user_id}")
            await sio.emit('image_error', {
                'message': '인증이 필요합니다.',
                'timestamp': datetime.now().isoformat()
            }, room=sid)
            return
        
        # 보안: 토큰의 user_id가 실제 이미지를 보낼 사용자와 일치하는지 확인
        logger.info(f"🔒 이미지 전송 보안 검증: user_id={user_id}, sid={sid}")
        
        project_id = int(room)
        
        # 이미지 처리 중 알림
        await sio.emit('image_processing', {
            'message': '이미지 처리 중...',
            'timestamp': datetime.now().isoformat()
        }, room=room)
        
        # 1. media-producer 직접 호출 (동기)
        # try:
        #     # 프론트엔드 API 명세서에 따르면 content에 base64 데이터를 전송
        #     # message_data 구조: { content: base64Data, file_name: "image.png", file_extension: "png", message_type: "IMAGE" }
        #     logger.info(f"📥 받은 message_data keys: {list(message_data.keys())}")
            
        #     image_data = message_data.get('content')  # 프론트엔드 명세서: content에 base64 데이터
            
        #     if not image_data:
        #         logger.error(f"❌ 이미지 데이터가 없습니다.")
        #         logger.error(f"   message_data keys: {list(message_data.keys())}")
        #         logger.error(f"   message_data: {message_data}")
        #         raise ValueError("이미지 데이터(content)가 필요합니다.")
            
        #     logger.info(f"📤 이미지 업로드 시작: user_id={user_id}, project_id={project_id}, file_name={message_data.get('file_name')}, image_data 길이: {len(image_data) if image_data else 0}")
            
        #     media_response = await upload_to_media_producer(
        #         project_id=project_id,
        #         user_id=user_id,
        #         image_data=image_data,
        #         file_name=message_data.get('file_name'),
        #         file_extension=message_data.get('file_extension')
        #     )
            
        #     # media_id, file_url 받음
        #     media_id = media_response.get('file_id') or media_response.get('media_id')  # media-producer 응답 형식에 맞게
        #     file_url_response = media_response.get('file_url')  # media-producer 응답: "/media/1/xxx.png"
        #     file_name = media_response.get('file_name') or message_data.get('file_name') or 'image.png'
            
        #     if not media_id or not file_url_response:
        #         raise ValueError("media-producer 응답에 media_id 또는 file_url이 없습니다")
            
        #     # ⚠️ 파일명만 저장 (경로 제거)
        #     # media-producer 응답: "/media/1/a23844ad-xxx.png" -> "a23844ad-xxx.png"만 저장
        #     # file_name이 이미 있으면 사용, 없으면 file_url에서 추출
        #     if not file_name or file_name == 'image.png':
        #         # file_url에서 파일명 추출 (마지막 경로)
        #         file_name = file_url_response.split('/')[-1] if file_url_response else 'image.png'
            
        #     # DB에 저장할 때는 파일명만 사용
        #     file_url = file_name  # 파일명만 저장
            
        #     logger.info(f"✅ media-producer 업로드 완료: media_id={media_id}, file_url_original={file_url_response}, file_name={file_name}, file_url_stored={file_url}")
            
        # except Exception as e:
        #     logger.error(f"❌ media-producer 업로드 실패: {e}")
        #     await sio.emit('image_error', {
        #         'message': '이미지 업로드 실패',
        #         'timestamp': datetime.now().isoformat()
        #     }, room=sid)
        #     return
        # 1. message_data에서 file_url 추출
        file_url = message_data.get('file_name')

        if not file_url:
            logger.error(f"❌ file_name이 없습니다.")
            logger.error(f"   message_data keys: {list(message_data.keys())}")
            logger.error(f"   message_data: {message_data}")
            raise ValueError("file_name이 필요합니다.")

        # 2. Redis에서 message_id 생성 (MySQL 저장 전, 중복 저장 방지용)
        logger.info(f"🆔 이미지 메시지 message_id 생성 시작")
        message_id = await generate_message_id()
        logger.info(f"🆔 이미지 메시지 message_id 생성 완료: message_id={message_id}")
        
        # 3. media-producer 호출해서 message_id 업데이트 (동기)
        media_response = await update_to_media_producer(
            message_id=message_id,
            file_name=file_url,
        )
        logger.info(f"✅ media-producer 업데이트 완료: {media_response}")

        # 4. 직접 MySQL 저장 (Message, MediaFile, CanvasRoom, CanvasLayer)
        saved_message_id = None
        saved_canvas_id = None
        saved_file_url = file_url
        
        try:
            async with AsyncSessionLocal() as db:
                try:
                    # 3-1. Message 저장 (Redis에서 생성한 message_id 사용, canvas_id는 나중에 업데이트)
                    message = Message(
                        message_id=message_id,  # Redis에서 생성한 ID 사용
                        project_id=project_id,
                        sender_id=user_id,
                        content=file_url,
                        message_type=MessageType.IMAGE,
                        canvas_id=None,  # 나중에 업데이트
                        is_deleted=False,
                        is_updated=False
                    )
                    db.add(message)
                    await db.flush()  # flush로 ID 확인
                    
                    # flush 후 message_id 확인
                    logger.info(f"🔍 Message flush 후 message_id: {message.message_id} (type: {type(message.message_id)})")
                    
                    if message.message_id != message_id:
                        logger.warning(f"⚠️ Message ID 불일치: 설정한 값={message_id}, 실제 값={message.message_id}")
                    
                        await db.commit()
                        await db.refresh(message)
                    
                    logger.info(f"✅ Message 저장 완료: 최종 message_id={message.message_id} (type: {type(message.message_id)})")
                    message_id = message.message_id  # 최종 확인된 ID 사용
                    
                    # 3-2. MediaFile 저장 (message_id 확실히 검증 후 저장)
                    # message_id가 유효한지 다시 한 번 확인
                    if not message_id or message_id == 0:
                        raise ValueError(f"MediaFile 저장 전 message_id 검증 실패: message_id={message_id}")
                    
                    # ⚠️ 중복 저장 방지: 같은 file_url이 이미 존재하는지 확인
                    # media-producer 응답은 상대 경로로 저장되므로 파일명으로 중복 체크
                    # file_url: "/media/1/531b264b-7515-48cd-91a4-ef775ea402b3.png"
                    # file_name: "531b264b-7515-48cd-91a4-ef775ea402b3.png"
                    # if not extracted_filename and file_url:
                    #     # file_url에서 파일명 추출 (마지막 경로)
                    #     extracted_filename = file_url.split('/')[-1]
                    
                    logger.info(f"🔍 MediaFile 중복 체크: file_url={file_url}")
                    
                    # 파일명과 프로젝트 ID로 중복 체크 (가장 확실한 방법)
                    existing_media_query = select(MediaFile).where(
                        MediaFile.project_id == project_id,
                        MediaFile.file_name == file_url
                    )
                    existing_media_result = await db.execute(existing_media_query)
                    existing_media = existing_media_result.scalar_one_or_none()
                    
                    if existing_media:
                        logger.warning(f"⏭️ MediaFile 중복 저장 방지: 이미 존재함 (id={existing_media.id}, message_id={existing_media.message_id}, file_url={file_url})")
                        # 기존 MediaFile 사용
                        media_file = existing_media
                        # message_id가 다르면 업데이트
                        if existing_media.message_id != int(message_id):
                            logger.info(f"🔧 MediaFile message_id 업데이트: {existing_media.message_id} -> {message_id}")
                            existing_media.message_id = int(message_id)
                            await db.commit()
                            await db.refresh(media_file)
                    else:
                        # 새로 생성
                        media_file = MediaFile(
                            project_id=project_id,
                            message_id=int(message_id),  # 명시적으로 int로 변환
                            uploader_id=user_id,
                            file_name=file_url,
                            file_url=f"/media/{user_id}/{file_url}",
                            version=1,
                            tag="chat-image",  # chat-producer에서 직접 저장한 것임을 표시
                            created_at=datetime.now(),  # 명시적으로 설정
                            updated_at=datetime.now()   # 명시적으로 설정
                        )
                        logger.info(f"🔍 MediaFile 생성: message_id={media_file.message_id} (type: {type(media_file.message_id)})")
                        # db.add(media_file)
                        # await db.flush()  # flush하여 ID 할당 확인
                        # await db.commit()
                        # await db.refresh(media_file)
                        
                        # MediaFile의 message_id 확인
                        if media_file.message_id != int(message_id):
                            logger.error(f"❌ MediaFile message_id 불일치: 저장하려던 값={message_id}, 실제 저장된 값={media_file.message_id}")
                        else:
                            logger.info(f"✅ MediaFile message_id 저장 확인: {media_file.message_id}")
                    
                    logger.info(f"✅ MediaFile 저장 완료: id={media_file.id}, message_id={media_file.message_id}")
                    
                    # 3-3. CanvasRoom 생성 (file_url 포함) - 중복 체크
                    # 같은 media_id로 이미 CanvasRoom이 있는지 확인
                    existing_canvas_query = select(CanvasRoom).where(
                        CanvasRoom.media_id == media_file.id
                    )
                    existing_canvas_result = await db.execute(existing_canvas_query)
                    existing_canvas = existing_canvas_result.scalar_one_or_none()
                    
                    if existing_canvas:
                        logger.warning(f"⏭️ CanvasRoom 중복 저장 방지: 이미 존재함 (canvas_id={existing_canvas.canvas_id}, media_id={media_file.id})")
                        canvas_room = existing_canvas
                        canvas_id = canvas_room.canvas_id
                    else:
                        canvas_room = CanvasRoom(
                            media_id=media_file.id,
                            file_url=file_url,
                            project_id=project_id,
                            creator_id=user_id
                        )
                        db.add(canvas_room)
                        await db.flush()  # ID 할당을 위해 flush
                        canvas_id = canvas_room.canvas_id
                        await db.commit()
                        await db.refresh(canvas_room)
                    
                    if not canvas_id or canvas_id == 0:
                        raise ValueError(f"CanvasRoom 생성 실패: canvas_id가 유효하지 않음 ({canvas_id})")
                    
                    logger.info(f"✅ CanvasRoom 생성 완료: canvas_id={canvas_id}, media_id={media_file.id}")
                    
                    # 3-4. 프로젝트 멤버 조회 (채팅방의 모든 유저)
                    logger.info(f"🔍 프로젝트 멤버 조회 시작: project_id={project_id}")
                    members_query = select(ProjectMember).where(
                        ProjectMember.project_id == project_id
                    )
                    members_result = await db.execute(members_query)
                    members = members_result.scalars().all()
                    
                    logger.info(f"🔍 프로젝트 멤버 조회 완료: {len(members)}명")
                    
                    if len(members) == 0:
                        logger.error(f"❌ 프로젝트 멤버가 없습니다 (project_id={project_id}). CanvasLayer를 생성할 수 없습니다.")
                        raise ValueError(f"프로젝트 멤버가 없습니다: project_id={project_id}")
                    
                    # 각 멤버의 user_id 로그 출력
                    member_ids = [m.user_id for m in members]
                    logger.info(f"🔍 멤버 user_id 목록: {member_ids}")
                    
                    # 3-5. 각 멤버별로 CanvasLayer 생성 (채팅방의 모든 유저마다 하나씩)
                    layers_to_add = []
                    for idx, member in enumerate(members):
                        try:
                            # 사용자 정보 조회 (레이어 이름용 - 닉네임 사용)
                            user_query = select(User).where(User.user_id == member.user_id)
                            user_result = await db.execute(user_query)
                            user = user_result.scalar_one_or_none()
                            
                            # 레이어 이름은 유저 닉네임만 사용 (예: "이드니형님")
                            if user and user.nickname:
                                layer_name = user.nickname
                            elif user:
                                # nickname이 없는 경우 (이론적으로는 발생하지 않지만 안전장치)
                                layer_name = user.name
                            else:
                                layer_name = f"User {member.user_id}"
                            
                            logger.info(f"🔍 CanvasLayer 생성 준비: 멤버 {idx+1}/{len(members)} - user_id={member.user_id}, nickname={layer_name}, canvas_id={canvas_id}")
                            
                            canvas_layer = CanvasLayer(
                                canvas_id=int(canvas_id),  # 명시적으로 int 변환
                                user_id=int(member.user_id),  # 명시적으로 int 변환
                                layer_name=layer_name,
                                is_visible=True,
                                created_at=datetime.now()  # 명시적으로 설정
                            )
                            layers_to_add.append((canvas_layer, member.user_id, layer_name))
                            
                        except Exception as e:
                            logger.error(f"❌ CanvasLayer 객체 생성 실패 (member {idx+1}, user_id={member.user_id}): {e}")
                            import traceback
                            logger.error(traceback.format_exc())
                    
                    # 모든 레이어를 한번에 DB에 추가
                    layer_count = 0
                    if layers_to_add:
                        logger.info(f"🔍 {len(layers_to_add)}개 CanvasLayer를 DB에 추가 시작")
                        for canvas_layer, member_user_id, layer_name in layers_to_add:
                            try:
                                db.add(canvas_layer)
                                layer_count += 1
                                logger.info(f"✅ CanvasLayer DB 추가: user_id={member_user_id}, layer_name={layer_name}")
                            except Exception as e:
                                logger.error(f"❌ CanvasLayer DB 추가 실패 (user_id={member_user_id}): {e}")
                                import traceback
                                logger.error(traceback.format_exc())
                        
                        # 모든 레이어 commit
                        try:
                            await db.flush()  # 먼저 flush하여 ID 할당 확인
                            await db.commit()
                            logger.info(f"✅ CanvasLayer commit 완료: {layer_count}개 레이어 저장됨 (canvas_id={canvas_id})")
                            
                            # 생성 확인을 위해 다시 조회
                            check_query = select(CanvasLayer).where(CanvasLayer.canvas_id == canvas_id)
                            check_result = await db.execute(check_query)
                            created_layers = check_result.scalars().all()
                            logger.info(f"🔍 DB 확인: 실제 생성된 레이어 수 = {len(created_layers)}개")
                            for layer in created_layers:
                                logger.info(f"   - layer_id={layer.canvas_layer_id}, user_id={layer.user_id}, layer_name={layer.layer_name}")
                        except Exception as e:
                            await db.rollback()
                            logger.error(f"❌ CanvasLayer commit 실패: {e}")
                            import traceback
                            logger.error(traceback.format_exc())
                            raise
                    else:
                        logger.warning(f"⚠️ CanvasLayer가 생성되지 않음: layers_to_add가 비어있음 (project_id={project_id})")
                    
                    # 3-6. Message의 canvas_id 업데이트
                    update_stmt = update(Message).where(
                        Message.message_id == message_id
                    ).values(canvas_id=canvas_id)
                    await db.execute(update_stmt)
                    await db.commit()
                    
                    logger.info(f"✅ Message canvas_id 업데이트 완료: message_id={message_id}, canvas_id={canvas_id}")
                    
                    # 변수 저장 (최종 브로드캐스트용)
                    saved_message_id = message_id
                    saved_canvas_id = canvas_id
                    saved_file_url = file_url
                    
                except Exception as e:
                    await db.rollback()
                    logger.error(f"❌ MySQL 저장 실패: {e}")
                    import traceback
                    logger.error(traceback.format_exc())
                    raise
                    
        except Exception as e:
            logger.error(f"❌ 이미지 저장 처리 실패: {e}")
            import traceback
            logger.error(traceback.format_exc())
            await sio.emit('image_error', {
                'message': '이미지 저장 실패',
                'timestamp': datetime.now().isoformat()
            }, room=sid)
            return
        
        # 3. Socket.IO로 프론트에 즉시 브로드캐스트
        try:
            # 사용자 상세 정보 조회
            user_detail = await get_user_detail(user_id)
            
            # 최종 메시지 데이터 구성
            final_message = {
                'message_id': saved_message_id,
                'user_id': user_id,
                'user_info': user_detail,
                'content': saved_file_url,
                'message_type': 'IMAGE',
                'canvas_id': saved_canvas_id,
                'project_id': project_id,  # 채팅방 목록 업데이트용
                'timestamp': datetime.now(timezone.utc).isoformat()
            }
            
            # 이미지 처리 완료 알림 (프론트엔드 API 명세서에 맞춤)
            # 프론트엔드에서 http://localhost:8003/media/${data.user_id}/${data.content} 형식으로 사용
            # content는 파일명만 전송 (프론트엔드에서 user_id와 조합하여 URL 생성)
            await sio.emit('image_complete', {
                'message': '이미지 처리 완료',
                'message_id': saved_message_id,
                'canvas_id': saved_canvas_id,
                'user_id': user_id,
                'content': saved_file_url,  # 파일명 (예: "xxx.png") - 프론트엔드에서 /media/{user_id}/{content}로 조합
                'message_type': 'IMAGE',
                'user_info': user_detail,
                'project_id': project_id,  # 채팅방 목록 업데이트용
                'timestamp': datetime.now(timezone.utc).isoformat()
            }, room=room)
            
            # 방의 모든 사용자에게 브로드캐스트 (전송자 제외 - skip_sid)
            await socketio_service.send_message(room, final_message, skip_sid=sid)
            
            # Redis에 마지막 메시지 저장
            try:
                from redis_service import get_redis_service
                redis_service = get_redis_service()
                
                # 이미지 메시지 데이터 구성 (마지막 메시지용)
                last_message_data = {
                    "user_id": user_id,
                    "content": saved_file_url,  # 파일명
                    "message_type": "IMAGE",
                    "canvas_id": saved_canvas_id,
                    "message_id": saved_message_id,
                    "timestamp": datetime.now(timezone.utc).isoformat()
                }
                
                await redis_service.set_last_message(project_id, last_message_data)
                logger.info(f"✅ 이미지 메시지 마지막 메시지 저장 완료: project_id={project_id}")
            except Exception as redis_error:
                logger.error(f"❌ 이미지 메시지 마지막 메시지 저장 실패: {redis_error}")
                # Redis 실패는 치명적이지 않으므로 계속 진행
            
            # 읽지 않은 메시지 개수 증가 (메시지 전송자 제외한 모든 멤버)
            await increment_unread_count_for_members(project_id, user_id)
            
            logger.info(f"✅ 이미지 메시지 브로드캐스트 완료: message_id={saved_message_id}, canvas_id={saved_canvas_id}")
            
        except Exception as e:
            logger.error(f"❌ Socket.IO 브로드캐스트 실패: {e}")
            # 브로드캐스트 실패는 치명적이지 않으므로 계속 진행
            
    except Exception as e:
        logger.error(f"❌ 이미지 메시지 처리 실패: {e}")
        await sio.emit('image_error', {
            'message': f'이미지 처리 오류: {str(e)}',
            'timestamp': datetime.now().isoformat()
        }, room=sid)

async def save_message_to_mysql(user_id: int, project_id: int, content: str, message_type: MessageType):
    """MySQL에 메시지 저장 (중복 체크 포함)"""
    import uuid
    save_id = str(uuid.uuid4())[:8]
    logger.info(f"💾 [save_message_to_mysql 시작] save_id={save_id}, user_id={user_id}, project_id={project_id}, content={content[:30]}...")
    
    try:
        async with AsyncSessionLocal() as db:
            # 중복 체크: 최근 10초 내에 같은 메시지가 저장되었는지 확인
            from sqlalchemy import select, and_
            from datetime import datetime, timedelta
            
            check_time = datetime.now() - timedelta(seconds=10)
            logger.info(f"💾 [save_id={save_id}] 중복 체크 시작: check_time={check_time}")
            
            duplicate_check = select(Message).where(
                and_(
                    Message.project_id == project_id,
                    Message.sender_id == user_id,
                    Message.content == content,
                    Message.message_type == message_type,
                    Message.created_at >= check_time
                )
            ).limit(1)
            
            result = await db.execute(duplicate_check)
            existing_message = result.scalar_one_or_none()
            
            if existing_message:
                logger.warning(f"⚠️ [save_id={save_id}] 중복 메시지 감지: project_id={project_id}, sender_id={user_id}, content={content[:30]}..., message_id={existing_message.message_id} (건너뜀)")
                return existing_message.message_id
            
            logger.info(f"💾 [save_id={save_id}] 중복 없음, 메시지 생성 시작")
            
            # 메시지 생성
            message = Message(
                project_id=project_id,
                sender_id=user_id,
                content=content,
                message_type=message_type,
                canvas_id=None,  # 텍스트 메시지는 canvas_id 없음
                reply_to=None,
                is_deleted=False,
                is_updated=False
            )
            
            logger.info(f"💾 [save_id={save_id}] Message 객체 생성 완료, session.add 호출 전")
            db.add(message)
            logger.info(f"💾 [save_id={save_id}] session.add 완료, commit 호출 전")
            
            await db.commit()
            logger.info(f"💾 [save_id={save_id}] commit 완료")
            
            await db.refresh(message)
            logger.info(f"💾 [save_id={save_id}] refresh 완료")
            
            logger.info(f"✅ [save_message_to_mysql 완료] save_id={save_id}, message_id={message.message_id}")
            return message.message_id
            
    except Exception as e:
        logger.error(f"❌ [save_message_to_mysql 실패] save_id={save_id if 'save_id' in locals() else 'unknown'}, error={e}")
        import traceback
        logger.error(traceback.format_exc())
        raise

async def save_message_to_redis(project_id: int, user_id: int, content: str, message_type: MessageType, isSchedule: bool = False):
    """Redis에 최근 메시지 저장 (캐싱)"""
    try:
        # Redis 서비스 사용
        from redis_service import get_redis_service
        
        redis_service = get_redis_service()
        
        # 메시지 데이터 구성
        message_data = {
            "user_id": user_id,
            "content": content,
            "message_type": message_type.value,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "isSchedule": isSchedule  # AI 모델로 판단한 일정 메시지 여부
        }
        
        # 1. 메시지 배열에 추가 (기존 방식)
        await redis_service.add_message_to_cache(project_id, message_data)
        
        # 2. 마지막 메시지로도 저장 (신규 추가)
        await redis_service.set_last_message(project_id, message_data)
        
        logger.info(f"✅ Redis 저장 완료: project_id={project_id}")
        
    except Exception as e:
        logger.error(f"❌ Redis 저장 실패: {e}")
        # Redis 실패는 치명적이지 않으므로 계속 진행

async def save_canvas_to_redis(sid: str, room: str, canvas_data: Dict):
    """
    캔버스 그리기 데이터를 Redis에 저장
    
    Args:
        sid: Socket.IO 세션 ID
        room: 방 ID (project_id)
        canvas_data: 캔버스 데이터 {
            'canvas_id': int,
            'layer_id': int,
            'object_type': str,  # LINE, RECTANGLE, CIRCLE, PEN
            'x': int,
            'y': int,
            'points': List[Dict],  # PEN 전용
            'fill': str,
            'stroke': str,
            'radius': int,  # CIRCLE 전용
            'width': int,  # RECTANGLE 전용
            'height': int,  # RECTANGLE 전용
            'z_index': int,
            ...
        }
    """
    try:
        # 사용자 정보 가져오기
        user_info = socketio_service.connected_users.get(sid, {})
        user_id = user_info.get('user_id')
        
        if not user_id:
            logger.warning(f"⚠️ 사용자 ID 없음: sid={sid}, Redis 저장 건너뜀")
            return
        
        # Redis 서비스 사용
        from redis_service import get_redis_service
        
        redis_service = get_redis_service()
        
        # canvas_data에서 필수 정보 추출
        canvas_id = canvas_data.get('canvas_id')
        layer_id = canvas_data.get('layer_id')
        
        if not canvas_id or not layer_id:
            logger.warning(f"⚠️ canvas_id 또는 layer_id 없음: canvas_data={canvas_data}, Redis 저장 건너뜀")
            return
        
        # 캔버스 객체 데이터 구성
        canvas_object = {
            "user_id": user_id,
            "object_type": canvas_data.get('object_type'),
            "x": canvas_data.get('x'),
            "y": canvas_data.get('y'),
            "points": canvas_data.get('points'),
            "fill": canvas_data.get('fill'),
            "stroke": canvas_data.get('stroke'),
            "radius": canvas_data.get('radius'),
            "width": canvas_data.get('width'),
            "height": canvas_data.get('height'),
            "z_index": canvas_data.get('z_index', 0),
            "timestamp": datetime.now().isoformat()
        }
        
        # canvas_layer_object_id가 필수 (서버에서 이미 생성됨)
        object_id = canvas_data.get('canvas_layer_object_id')
        if object_id:
            canvas_object['canvas_layer_object_id'] = object_id
            logger.debug(f"🔍 Redis 저장 시 canvas_layer_object_id 포함: {object_id}")
        else:
            logger.warning(f"⚠️ canvas_layer_object_id가 없음: {canvas_data}")
            # ID가 없으면 저장하지 않음
            return None
        
        # Redis에 저장
        await redis_service.add_canvas_object_to_cache(
            canvas_id=canvas_id,
            layer_id=layer_id,
            canvas_object=canvas_object
        )
        
        logger.info(f"✅ 캔버스 Redis 저장 완료: canvas_id={canvas_id}, layer_id={layer_id}, user_id={user_id}, canvas_layer_object_id={canvas_object.get('canvas_layer_object_id')}")
        
        # canvas_object 반환
        return canvas_object
        
    except Exception as e:
        logger.error(f"❌ 캔버스 Redis 저장 실패: {e}")
        # Redis 실패는 치명적이지 않으므로 계속 진행

async def send_canvas_to_kafka(sid: str, room: str, canvas_data: Dict):
    """캔버스 그리기 데이터를 Kafka로 전송 (MySQL 저장용)"""
    try:
        # 사용자 정보 가져오기
        user_info = socketio_service.connected_users.get(sid, {})
        user_id = user_info.get('user_id')
        
        if not user_id:
            logger.warning(f"⚠️ 사용자 ID 없음: sid={sid}, Kafka 전송 건너뜀")
            return
        
        # Kafka 서비스 사용
        from services.kafka_service import get_kafka_service
        
        kafka_service = get_kafka_service()
        
        # canvas_data에서 필수 정보 추출
        canvas_id = canvas_data.get('canvas_id')
        layer_id = canvas_data.get('layer_id')
        
        if not canvas_id or not layer_id:
            logger.warning(f"⚠️ canvas_id 또는 layer_id 없음: canvas_data={canvas_data}, Kafka 전송 건너뜀")
            return
        
        # Kafka 메시지 데이터 구성
        # 주의: send_canvas_event가 이미 event_type, canvas_id, timestamp를 추가하므로
        # data에는 실제 객체 데이터와 메타데이터만 포함
        # canvas_layer_object_id는 이미 서버에서 생성되어 확정됨
        object_id = canvas_data.get('canvas_layer_object_id')
        if not object_id:
            logger.warning(f"⚠️ canvas_layer_object_id가 없음: {canvas_data}, Kafka 전송 건너뜀")
            return
        
        kafka_message = {
            "layer_id": layer_id,
            "user_id": user_id,
            "project_id": int(room),
            "canvas_layer_object_id": object_id,  # 서버에서 생성한 확정 ID
            "object_type": canvas_data.get('object_type'),
            "x": canvas_data.get('x'),
            "y": canvas_data.get('y'),
            "points": canvas_data.get('points'),
            "fill": canvas_data.get('fill'),
            "stroke": canvas_data.get('stroke'),
            "radius": canvas_data.get('radius'),
            "width": canvas_data.get('width'),
            "height": canvas_data.get('height'),
            "z_index": canvas_data.get('z_index', 0)
        }
        
        # Kafka로 전송
        # send_canvas_event가 {"event_type": ..., "canvas_id": ..., "data": kafka_message, "timestamp": ...} 형태로 전송
        success = kafka_service.send_canvas_event(
            event_type="canvas_object_created",
            canvas_id=str(canvas_id),
            data=kafka_message
        )
        
        if success:
            logger.info(f"✅ 캔버스 Kafka 전송 완료: canvas_id={canvas_id}, layer_id={layer_id}, user_id={user_id}")
        else:
            logger.warning(f"⚠️ 캔버스 Kafka 전송 실패: canvas_id={canvas_id}")
        
    except Exception as e:
        logger.error(f"❌ 캔버스 Kafka 전송 실패: {e}")
        # Kafka 실패는 치명적이지 않으므로 계속 진행

async def increment_unread_count_for_members(project_id: int, sender_user_id: int):
    """
    채팅방의 모든 멤버에게 읽지 않은 메시지 개수 증가 (전송자 제외)
    
    Args:
        project_id: 프로젝트 ID (채팅방 ID)
        sender_user_id: 메시지 전송자 ID (이 사람은 제외)
    """
    try:
        from redis_service import get_redis_service
        from db.database import AsyncSessionLocal
        from models.project import ProjectMember
        
        redis_service = get_redis_service()
        
        # 프로젝트 멤버 조회 (DB에서)
        async with AsyncSessionLocal() as db:
            members_query = select(ProjectMember).where(
                ProjectMember.project_id == project_id
            )
            members_result = await db.execute(members_query)
            members = members_result.scalars().all()
            
            # 전송자 제외한 모든 멤버에게 읽지 않은 메시지 개수 증가
            increment_count = 0
            for member in members:
                if member.user_id != sender_user_id:
                    # Redis 연결 확인
                    if not redis_service.redis_client:
                        logger.warning(f"⚠️ Redis 연결이 없습니다. user_id={member.user_id}, project_id={project_id}")
                        try:
                            await redis_service.connect()
                        except Exception as conn_error:
                            logger.error(f"❌ Redis 연결 실패: {conn_error}")
                            continue
                    
                    await redis_service.increment_unread_count(member.user_id, project_id)
                    increment_count += 1
                    logger.debug(f"📈 읽지 않은 메시지 개수 증가: user_id={member.user_id}, project_id={project_id}")
            
            logger.info(f"✅ 읽지 않은 메시지 개수 증가 완료: project_id={project_id}, sender_user_id={sender_user_id}, 증가 대상: {increment_count}명 (총 멤버: {len(members)}명)")
            
    except Exception as e:
        logger.error(f"❌ 읽지 않은 메시지 개수 증가 실패: {e}")
        # 실패해도 메시지 전송은 계속 진행

async def send_message_to_kafka(user_id: int, project_id: int, content: str, message_type: MessageType, extra: Optional[Dict] = None):
    """Kafka로 메시지 전송 (다른 서비스와 동기화)"""
    import uuid
    kafka_send_id = str(uuid.uuid4())[:8]
    logger.info(f"📤 [Kafka 전송 시작] send_id={kafka_send_id}, user_id={user_id}, project_id={project_id}, content={content[:30]}...")
    
    try:
        kafka_service = get_kafka_service()
        logger.info(f"📤 [send_id={kafka_send_id}] KafkaService 인스턴스 획득 완료")
        
        # Kafka로 메시지 전송
        metadata = {
            "message_type": message_type.value
        }
        if extra:
            metadata.update(extra)
        
        logger.info(f"📤 [send_id={kafka_send_id}] ⭐ metadata 구성 완료: {metadata}")
        logger.info(f"📤 [send_id={kafka_send_id}] ⭐ isSchedule 확인: raw={metadata.get('isSchedule')}, type={type(metadata.get('isSchedule'))}, bool={bool(metadata.get('isSchedule', False))}")
        logger.info(f"📤 [send_id={kafka_send_id}] send_chat_message 호출 전")
        result = kafka_service.send_chat_message(
            user_id=str(user_id),
            room_id=str(project_id),
            content=content,
            metadata=metadata
        )
        logger.info(f"📤 [send_id={kafka_send_id}] send_chat_message 호출 완료: result={result}")
        
        logger.info(f"✅ [Kafka 전송 완료] send_id={kafka_send_id}, user_id={user_id}, project_id={project_id}")
        
    except Exception as e:
        logger.error(f"❌ [Kafka 전송 실패] send_id={kafka_send_id}, error={e}")
        import traceback
        logger.error(traceback.format_exc())
        # Kafka 실패는 치명적이지 않으므로 계속 진행

async def save_system_message(project_id: int, content: str, sender_id: int = 0):
    """
    시스템 메시지를 저장 (일반 채팅 메시지와 동일한 방식)
    - Redis에 저장 (캐싱)
    - Kafka로 전송 → chat-consumer에서 MySQL 저장
    
    Args:
        project_id: 프로젝트 ID (채팅방 ID)
        content: 시스템 메시지 내용 (예: "홍길동님이 나갔습니다.")
        sender_id: 무시됨 (항상 0으로 설정)
    """
    try:
        # 시스템 메시지는 항상 sender_id=0 (시스템)
        system_sender_id = 0
        
        logger.info(f"💬 [시스템 메시지 저장 시작] project_id={project_id}, content={content}, sender_id={system_sender_id}")
        
        # 1. Redis에서 message_id 생성 (일반 채팅 메시지와 동일)
        logger.info(f"💬 [시스템 메시지] message_id 생성 시작")
        message_id = await generate_message_id()
        logger.info(f"💬 [시스템 메시지] message_id 생성 완료: {message_id}")
        
        # 2. Redis에 저장 (채팅방에 표시되도록, 일반 채팅 메시지와 동일)
        try:
            from redis_service import get_redis_service
            redis_service = get_redis_service()
            
            message_data = {
                "message_id": message_id,
                "user_id": system_sender_id,  # 항상 0 (시스템)
                "content": content,
                "message_type": MessageType.SYSTEM.value,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "isSchedule": False
            }
            
            await redis_service.add_message_to_cache(project_id, message_data)
            await redis_service.set_last_message(project_id, message_data)
            
            logger.info(f"✅ [시스템 메시지 Redis 저장 완료] project_id={project_id}")
        except Exception as redis_error:
            logger.warning(f"⚠️ [시스템 메시지 Redis 저장 실패] {redis_error} (무시하고 계속 진행)")
        
        # 3. Socket.IO로 실시간 브로드캐스트 (일반 채팅 메시지와 동일한 형식)
        try:
            # 프론트엔드 API 명세서에 맞춘 메시지 데이터 구성
            # 프론트엔드 수신 형식: socket.on("chat_message", (data) => { ... })
            system_message_data = {
                'message_id': message_id,
                'message_type': MessageType.SYSTEM.value,
                'content': content,
                'user_id': system_sender_id,  # 항상 0 (시스템)
                'user_info': None,  # 시스템 메시지는 사용자 정보 없음
                'project_id': project_id,  # 채팅방 목록 업데이트용
                'timestamp': datetime.now(timezone.utc).isoformat(),
                'isSchedule': False
            }
            
            # Socket.IO로 브로드캐스트 (모든 사용자에게 전송, skip_sid=None으로 전송자 제외 없음)
            await sio.emit('chat_message', system_message_data, room=str(project_id), skip_sid=None)
            logger.info(f"✅ [시스템 메시지 Socket.IO 브로드캐스트 완료] project_id={project_id}, message_id={message_id}")
        except Exception as socket_error:
            logger.error(f"❌ [시스템 메시지 Socket.IO 브로드캐스트 실패] {socket_error}")
            import traceback
            logger.error(traceback.format_exc())
            # Socket.IO 실패는 치명적이지 않으므로 계속 진행
        
        # 4. Kafka로 전송 (chat-consumer에서 MySQL 저장, 일반 채팅 메시지와 동일)
        try:
            await send_message_to_kafka(
                user_id=system_sender_id,  # 항상 0 (시스템)
                project_id=project_id,
                content=content,
                message_type=MessageType.SYSTEM,
                extra={"message_id": message_id}
            )
            logger.info(f"✅ [시스템 메시지 Kafka 전송 완료] project_id={project_id}, message_id={message_id}")
        except Exception as kafka_error:
            logger.error(f"❌ [시스템 메시지 Kafka 전송 실패] {kafka_error}")
            import traceback
            logger.error(traceback.format_exc())
            # Kafka 전송 실패는 치명적이지 않으므로 계속 진행
        
        return message_id
        
    except Exception as e:
        logger.error(f"❌ [시스템 메시지 저장 실패] project_id={project_id}, error={e}")
        import traceback
        logger.error(traceback.format_exc())
        # 시스템 메시지 저장 실패는 치명적이지 않으므로 예외를 발생시키지 않음
        return None

@sio.event
async def join_direct_chat(sid, data):
    """1대1 채팅방 입장"""
    try:
        user_id = data.get('user_id')
        friend_id = data.get('friend_id')
        
        if not user_id or not friend_id:
            await sio.emit('error', {'message': '사용자 ID와 친구 ID가 필요합니다.'}, room=sid)
            return
        
        # 1대1 채팅방 ID 생성 (일관성 있는 규칙)
        room_id = f"direct_{min(user_id, friend_id)}_{max(user_id, friend_id)}"
        
        # 방 입장
        await sio.enter_room(sid, room_id)
        
        # 사용자 정보 저장
        socketio_service.connected_users[sid] = {
            'user_id': user_id,
            'name': data.get('name', 'Unknown'),
            'room': room_id,
            'connected_at': datetime.now()
        }
        
        # 방 사용자 목록 업데이트
        if room_id not in socketio_service.room_users:
            socketio_service.room_users[room_id] = []
        socketio_service.room_users[room_id].append(sid)
        
        await sio.emit('joined_direct_chat', {
            'type': 'joined_direct_chat',  # 명세서에 맞춤
            'room': room_id,
            'friend_id': friend_id,
            'timestamp': datetime.now().isoformat()  # 명세서에 맞춤
        }, room=sid)
        
        # 방 사용자 목록 전송
        await socketio_service.send_room_users(room_id)
        
        logger.info(f"✅ 1대1 채팅방 입장: user_id={user_id}, friend_id={friend_id}, room={room_id}")
        
    except Exception as e:
        logger.error(f"❌ 1대1 채팅방 입장 실패: {e}")
        await sio.emit('error', {'message': f'채팅방 입장 실패: {str(e)}'}, room=sid)

async def get_user_detail(user_id: int) -> Dict:
    """사용자 상세 정보 조회"""
    try:
        async with AsyncSessionLocal() as db:
            query = select(User).where(User.user_id == user_id)
            result = await db.execute(query)
            user = result.scalar_one_or_none()
            
            if user:
                return {
                    "user_id": user.user_id,
                    "name": user.name,
                    "nickname": user.nickname,
                    "profile_image": user.profile_image,
                    "email": user.email
                }
            else:
                return {
                    "user_id": user_id,
                    "name": "Unknown",
                    "nickname": "unknown",
                    "profile_image": None,
                    "email": None
                }
    except Exception as e:
        logger.error(f"❌ 사용자 정보 조회 실패: {e}")
        return {
            "user_id": user_id,
            "name": "Unknown",
            "nickname": "unknown",
            "profile_image": None,
            "email": None
        }

# 전역 서비스 인스턴스
socketio_service = SocketIOService()
