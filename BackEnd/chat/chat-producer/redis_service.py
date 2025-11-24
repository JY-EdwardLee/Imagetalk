"""
Redis 서비스 (chat-producer 전용)
"""

import json
from typing import Optional, Dict, Any, List
from datetime import datetime
from dotenv import load_dotenv
import os
import redis.asyncio as redis
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

# 이 서비스 루트 .env 로드
load_dotenv(Path(__file__).parent / ".env")

# Redis 설정
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", None)
REDIS_DB = int(os.getenv("REDIS_DB", "0"))


class RedisService:
    def __init__(self):
        self.redis_client: Optional[redis.Redis] = None

    async def connect(self):
        try:
            logger.info(f"🔍 [Redis 연결 시도] REDIS_HOST={REDIS_HOST}, REDIS_PORT={REDIS_PORT}, REDIS_DB={REDIS_DB}, REDIS_PASSWORD={'설정됨' if REDIS_PASSWORD else '없음'}")
            
            self.redis_client = redis.Redis(
                host=REDIS_HOST,
                port=REDIS_PORT,
                password=REDIS_PASSWORD,
                db=REDIS_DB,
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5,
                retry_on_timeout=True,
                health_check_interval=30,
            )
            logger.info(f"🔍 [Redis 클라이언트 생성 완료] ping 시도 중...")
            
            ping_result = await self.redis_client.ping()
            logger.info(f"✅ [Redis 연결 성공] {REDIS_HOST}:{REDIS_PORT}, ping={ping_result}")
        except redis.ConnectionError as e:
            logger.error(f"❌ [Redis 연결 실패 - ConnectionError] host={REDIS_HOST}, port={REDIS_PORT}, error={e}")
            logger.error(f"❌ [상세 정보] 에러 타입: {type(e).__name__}, 에러 메시지: {str(e)}")
            import traceback
            logger.error(f"❌ [스택 트레이스]\n{traceback.format_exc()}")
            self.redis_client = None
        except redis.TimeoutError as e:
            logger.error(f"❌ [Redis 연결 실패 - TimeoutError] host={REDIS_HOST}, port={REDIS_PORT}, error={e}")
            logger.error(f"❌ [상세 정보] 에러 타입: {type(e).__name__}, 에러 메시지: {str(e)}")
            import traceback
            logger.error(f"❌ [스택 트레이스]\n{traceback.format_exc()}")
            self.redis_client = None
        except redis.AuthenticationError as e:
            logger.error(f"❌ [Redis 연결 실패 - AuthenticationError] host={REDIS_HOST}, port={REDIS_PORT}, error={e}")
            logger.error(f"❌ [상세 정보] 에러 타입: {type(e).__name__}, 에러 메시지: {str(e)}")
            logger.error(f"❌ [비밀번호 확인] REDIS_PASSWORD 설정 여부: {'설정됨' if REDIS_PASSWORD else '없음'}")
            import traceback
            logger.error(f"❌ [스택 트레이스]\n{traceback.format_exc()}")
            self.redis_client = None
        except Exception as e:
            logger.error(f"❌ [Redis 연결 실패 - 기타 에러] host={REDIS_HOST}, port={REDIS_PORT}, error={e}")
            logger.error(f"❌ [상세 정보] 에러 타입: {type(e).__name__}, 에러 메시지: {str(e)}")
            import traceback
            logger.error(f"❌ [스택 트레이스]\n{traceback.format_exc()}")
            self.redis_client = None

    async def close(self):
        if self.redis_client:
            await self.redis_client.close()
            logger.info("✅ Redis 연결 종료")

    async def get_recent_messages(self, project_id: int) -> Optional[List[Dict[str, Any]]]:
        if not self.redis_client:
            return None
        try:
            key = f"chat:messages:{project_id}"
            data = await self.redis_client.get(key)
            return json.loads(data) if data else None
        except Exception:
            return None

    async def set_last_message(self, project_id: int, message: Dict[str, Any]):
        """
        프로젝트의 마지막 메시지를 별도 키로 저장
        
        Args:
            project_id: 프로젝트 ID
            message: 메시지 데이터 (user_id, content, message_type, timestamp 등)
        """
        if not self.redis_client:
            return
        try:
            key = f"last_message:{project_id}"
            await self.redis_client.setex(
                key,
                604800,  # TTL: 7일 (604800초) - 채팅방 목록에서 마지막 메시지 표시용
                json.dumps(message, ensure_ascii=False, default=str)
            )
            logger.debug(f"✅ 마지막 메시지 저장: project_id={project_id}")
        except Exception as e:
            logger.error(f"❌ 마지막 메시지 저장 실패: {e}")

    async def add_message_to_cache(self, project_id: int, message: Dict[str, Any], max_messages: int = 100):
        if not self.redis_client:
            return
        key = f"chat:messages:{project_id}"
        data = await self.redis_client.get(key)
        messages = json.loads(data) if data else []
        messages.append(message)
        if len(messages) > max_messages:
            messages = messages[-max_messages:]
        await self.redis_client.setex(key, 3600, json.dumps(messages, ensure_ascii=False, default=str))

    async def add_canvas_object_to_cache(self, canvas_id: int, layer_id: int, canvas_object: Dict[str, Any], max_objects: int = 1000):
        """
        캔버스 객체를 Redis에 저장 (최근 그리기 데이터 캐싱)
        
        Args:
            canvas_id: 캔버스 ID
            layer_id: 레이어 ID
            canvas_object: 캔버스 객체 데이터 (object_type, x, y, points, fill, stroke 등)
            max_objects: 레이어당 최대 객체 수 (기본값: 1000)
        """
        if not self.redis_client:
            return
        try:
            # 레이어별로 객체 저장: canvas:{canvas_id}:layers:{layer_id}:objects
            key = f"canvas:{canvas_id}:layers:{layer_id}:objects"
            data = await self.redis_client.get(key)
            objects = json.loads(data) if data else []
            
            # 객체 추가
            objects.append(canvas_object)
            
            # 최대 개수 초과 시 오래된 것부터 제거
            if len(objects) > max_objects:
                objects = objects[-max_objects:]
            
            # Redis에 저장 (TTL: 24시간)
            await self.redis_client.setex(
                key, 
                86400,  # 24시간
                json.dumps(objects, ensure_ascii=False, default=str)
            )
            logger.info(f"✅ 캔버스 객체 Redis 저장: canvas_id={canvas_id}, layer_id={layer_id}")
        except Exception as e:
            logger.error(f"❌ 캔버스 객체 Redis 저장 실패: {e}")

    async def get_canvas_objects(self, canvas_id: int, layer_id: int) -> Optional[List[Dict[str, Any]]]:
        """
        레이어의 캔버스 객체 목록 조회
        
        Args:
            canvas_id: 캔버스 ID
            layer_id: 레이어 ID
            
        Returns:
            캔버스 객체 목록 또는 None
        """
        if not self.redis_client:
            return None
        try:
            key = f"canvas:{canvas_id}:layers:{layer_id}:objects"
            data = await self.redis_client.get(key)
            return json.loads(data) if data else None
        except Exception as e:
            logger.error(f"❌ 캔버스 객체 조회 실패: {e}")
            return None
    
    async def remove_canvas_object(self, canvas_id: int, layer_id: int, object_id: int) -> bool:
        """
        캔버스 객체를 Redis에서 제거
        
        Args:
            canvas_id: 캔버스 ID
            layer_id: 레이어 ID
            object_id: 객체 ID (canvas_layer_object_id 또는 temp_id)
            
        Returns:
            bool: 삭제 성공 여부
        """
        if not self.redis_client:
            logger.warning(f"⚠️ Redis 클라이언트가 없습니다. canvas_id={canvas_id}, layer_id={layer_id}, object_id={object_id}")
            return False
        try:
            key = f"canvas:{canvas_id}:layers:{layer_id}:objects"
            data = await self.redis_client.get(key)
            objects = json.loads(data) if data else []
            
            if not objects:
                logger.debug(f"🔍 Redis에 객체가 없음: canvas_id={canvas_id}, layer_id={layer_id}, object_id={object_id}")
                return False
            
            # object_id로 객체 찾아서 제거
            original_count = len(objects)
            
            # 방법 1: canvas_layer_object_id로 찾기 (DB에 저장된 객체)
            # 방법 2: temp_id로 찾기 (새로 그린 객체, MySQL 저장 전)
            objects = [
                obj for obj in objects 
                if obj.get('canvas_layer_object_id') != object_id and obj.get('temp_id') != object_id
            ]
            
            if len(objects) < original_count:
                # 객체가 제거되었으면 Redis에 저장
                await self.redis_client.setex(
                    key,
                    86400,  # 24시간
                    json.dumps(objects, ensure_ascii=False, default=str)
                )
                logger.info(f"✅ 캔버스 객체 Redis 삭제: canvas_id={canvas_id}, layer_id={layer_id}, object_id={object_id}, 삭제 전: {original_count}개, 삭제 후: {len(objects)}개")
                return True
            else:
                logger.debug(f"🔍 Redis에서 객체를 찾을 수 없음 (이미 삭제되었거나 ID가 일치하지 않음): canvas_id={canvas_id}, layer_id={layer_id}, object_id={object_id}")
                return False
        except Exception as e:
            logger.error(f"❌ 캔버스 객체 Redis 삭제 실패: {e}")
            return False
    
    async def update_canvas_object_position(self, canvas_id: int, layer_id: int, object_id: int, new_x: int, new_y: int, new_points: list = None) -> bool:
        """
        캔버스 객체의 위치를 Redis에서 업데이트
        
        Args:
            canvas_id: 캔버스 ID
            layer_id: 레이어 ID
            object_id: 객체 ID (canvas_layer_object_id)
            new_x: 새로운 X 좌표
            new_y: 새로운 Y 좌표
            new_points: PEN 타입인 경우 이동된 points 배열 (선택적)
            
        Returns:
            bool: 업데이트 성공 여부
        """
        if not self.redis_client:
            logger.warning(f"⚠️ Redis 클라이언트가 없습니다. canvas_id={canvas_id}, layer_id={layer_id}, object_id={object_id}")
            return False
        try:
            key = f"canvas:{canvas_id}:layers:{layer_id}:objects"
            data = await self.redis_client.get(key)
            objects = json.loads(data) if data else []
            
            if not objects:
                logger.debug(f"🔍 Redis에 객체가 없음: canvas_id={canvas_id}, layer_id={layer_id}, object_id={object_id}")
                return False
            
            # object_id로 객체 찾아서 위치 업데이트
            updated = False
            for obj in objects:
                if obj.get('canvas_layer_object_id') == object_id:
                    obj['x'] = new_x
                    obj['y'] = new_y
                    # PEN 타입인 경우 points 배열도 업데이트
                    if new_points is not None and obj.get('object_type') == 'PEN':
                        obj['points'] = new_points
                        logger.debug(f"🔍 Redis 객체 points 업데이트: object_id={object_id}, points_count={len(new_points)}")
                    updated = True
                    logger.debug(f"🔍 Redis 객체 위치 업데이트: object_id={object_id}, new_x={new_x}, new_y={new_y}")
                    break
            
            if updated:
                # 업데이트된 객체 목록을 Redis에 저장
                await self.redis_client.setex(
                    key,
                    86400,  # 24시간
                    json.dumps(objects, ensure_ascii=False, default=str)
                )
                logger.info(f"✅ 캔버스 객체 위치 Redis 업데이트: canvas_id={canvas_id}, layer_id={layer_id}, object_id={object_id}, x={new_x}, y={new_y}")
                return True
            else:
                logger.debug(f"🔍 Redis에서 객체를 찾을 수 없음: canvas_id={canvas_id}, layer_id={layer_id}, object_id={object_id}")
                return False
        except Exception as e:
            logger.error(f"❌ 캔버스 객체 위치 Redis 업데이트 실패: {e}")
            return False
    
    async def update_canvas_object_id(self, canvas_id: int, layer_id: int, temp_id: str, actual_id: int) -> bool:
        """
        Redis에 저장된 객체의 임시 ID를 실제 canvas_layer_object_id로 업데이트
        
        Args:
            canvas_id: 캔버스 ID
            layer_id: 레이어 ID
            temp_id: 임시 ID (temp_...)
            actual_id: 실제 canvas_layer_object_id
            
        Returns:
            bool: 업데이트 성공 여부
        """
        if not self.redis_client:
            logger.warning(f"⚠️ Redis 클라이언트가 없습니다. canvas_id={canvas_id}, layer_id={layer_id}, temp_id={temp_id}")
            return False
        try:
            key = f"canvas:{canvas_id}:layers:{layer_id}:objects"
            data = await self.redis_client.get(key)
            objects = json.loads(data) if data else []
            
            if not objects:
                logger.debug(f"🔍 Redis에 객체가 없음: canvas_id={canvas_id}, layer_id={layer_id}, temp_id={temp_id}")
                return False
            
            # temp_id로 객체 찾아서 canvas_layer_object_id 업데이트
            updated = False
            for obj in objects:
                if obj.get('temp_id') == temp_id:
                    obj['canvas_layer_object_id'] = actual_id
                    # temp_id는 제거 (실제 ID로 교체됨)
                    if 'temp_id' in obj:
                        del obj['temp_id']
                    updated = True
                    logger.debug(f"🔍 Redis 객체 ID 업데이트: temp_id={temp_id} → canvas_layer_object_id={actual_id}")
                    break
            
            if updated:
                # 업데이트된 객체 목록을 Redis에 저장
                await self.redis_client.setex(
                    key,
                    86400,  # 24시간
                    json.dumps(objects, ensure_ascii=False, default=str)
                )
                logger.info(f"✅ Redis 객체 ID 업데이트 완료: canvas_id={canvas_id}, layer_id={layer_id}, temp_id={temp_id} → actual_id={actual_id}")
                return True
            else:
                logger.debug(f"🔍 temp_id로 객체를 찾을 수 없음: canvas_id={canvas_id}, layer_id={layer_id}, temp_id={temp_id}")
                return False
        except Exception as e:
            logger.error(f"❌ Redis 객체 ID 업데이트 실패: {e}")
            return False

    async def increment_unread_count(self, user_id: int, project_id: int):
        """
        특정 사용자의 읽지 않은 메시지 개수 증가
        
        Args:
            user_id: 사용자 ID
            project_id: 프로젝트 ID (채팅방 ID)
        """
        if not self.redis_client:
            logger.warning(f"⚠️ Redis 클라이언트가 없습니다. user_id={user_id}, project_id={project_id}")
            return
        try:
            key = f"user:{user_id}:project:{project_id}:unread_count"
            new_count = await self.redis_client.incr(key)  # +1 증가
            await self.redis_client.expire(key, 2592000)  # 30일 TTL
            logger.info(f"✅ 읽지 않은 메시지 개수 증가: user_id={user_id}, project_id={project_id}, 새 개수: {new_count}")
        except Exception as e:
            logger.error(f"❌ 읽지 않은 메시지 개수 증가 실패: {e}")
            import traceback
            logger.error(traceback.format_exc())

    async def reset_unread_count(self, user_id: int, project_id: int):
        """
        읽지 않은 메시지 개수 초기화 (채팅방 입장 시)
        
        Args:
            user_id: 사용자 ID
            project_id: 프로젝트 ID (채팅방 ID)
        """
        if not self.redis_client:
            return
        try:
            key = f"user:{user_id}:project:{project_id}:unread_count"
            await self.redis_client.set(key, 0)
            await self.redis_client.expire(key, 2592000)  # 30일 TTL
            logger.info(f"✅ 읽지 않은 메시지 개수 초기화: user_id={user_id}, project_id={project_id}")
        except Exception as e:
            logger.error(f"❌ 읽지 않은 메시지 개수 초기화 실패: {e}")

    async def get_unread_count(self, user_id: int, project_id: int) -> int:
        """
        읽지 않은 메시지 개수 조회
        
        Args:
            user_id: 사용자 ID
            project_id: 프로젝트 ID (채팅방 ID)
            
        Returns:
            읽지 않은 메시지 개수 (기본값: 0)
        """
        if not self.redis_client:
            logger.warning(f"⚠️ Redis 클라이언트가 없습니다. user_id={user_id}, project_id={project_id}")
            return 0
        try:
            key = f"user:{user_id}:project:{project_id}:unread_count"
            count = await self.redis_client.get(key)
            result = int(count) if count else 0
            logger.debug(f"📊 읽지 않은 메시지 개수 조회: user_id={user_id}, project_id={project_id}, count={result}")
            return result
        except Exception as e:
            logger.error(f"❌ 읽지 않은 메시지 개수 조회 실패: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return 0

    async def add_canvas_comment_to_cache(self, canvas_id: int, layer_id: int, comment: Dict[str, Any], max_comments: int = 100):
        """
        말풍선을 Redis에 저장
        
        Args:
            canvas_id: 캔버스 ID
            layer_id: 레이어 ID
            comment: 말풍선 데이터 (layer_comment_id, x, y, creator_id, content, timestamp 등)
            max_comments: 레이어당 최대 말풍선 수 (기본값: 100)
        """
        if not self.redis_client:
            return
        try:
            # 레이어별로 말풍선 저장: canvas:{canvas_id}:layers:{layer_id}:comments
            key = f"canvas:{canvas_id}:layers:{layer_id}:comments"
            data = await self.redis_client.get(key)
            comments = json.loads(data) if data else []
            
            # layer_comment_id로 기존 말풍선 찾기
            layer_comment_id = comment.get('layer_comment_id')
            if layer_comment_id:
                # 기존 말풍선이 있으면 업데이트, 없으면 추가
                existing_index = None
                for i, c in enumerate(comments):
                    if c.get('layer_comment_id') == layer_comment_id:
                        existing_index = i
                        break
                
                if existing_index is not None:
                    # 기존 말풍선 업데이트 (threads는 유지하고 다른 필드만 업데이트)
                    existing_comment = comments[existing_index]
                    existing_comment.update({
                        'x': comment.get('x'),
                        'y': comment.get('y'),
                        'creator_id': comment.get('creator_id'),
                        'profile_image': comment.get('profile_image'),  # 프로필 이미지 포함
                        'content': comment.get('content'),
                        'timestamp': comment.get('timestamp'),
                        'created_at': comment.get('created_at')
                    })
                    # threads는 별도로 업데이트되므로 여기서는 유지
                    logger.debug(f"🔍 말풍선 업데이트: layer_comment_id={layer_comment_id}")
                else:
                    # 새 말풍선 추가
                    comment_data = {
                        'layer_comment_id': layer_comment_id,
                        'canvas_layer_id': layer_id,
                        'x': comment.get('x'),
                        'y': comment.get('y'),
                        'creator_id': comment.get('creator_id'),
                        'profile_image': comment.get('profile_image'),  # 프로필 이미지 포함
                        'content': comment.get('content'),
                        'timestamp': comment.get('timestamp'),
                        'created_at': comment.get('created_at'),
                        'threads': []  # 초기 threads는 빈 배열
                    }
                    comments.append(comment_data)
                    logger.debug(f"🔍 새 말풍선 추가: layer_comment_id={layer_comment_id}")
            else:
                # layer_comment_id가 없으면 임시 말풍선으로 추가 (나중에 ID 업데이트)
                comment_data = {
                    'canvas_layer_id': layer_id,
                    'x': comment.get('x'),
                    'y': comment.get('y'),
                    'creator_id': comment.get('creator_id'),
                    'profile_image': comment.get('profile_image'),  # 프로필 이미지 포함
                    'content': comment.get('content'),
                    'timestamp': comment.get('timestamp'),
                    'created_at': comment.get('created_at'),
                    'threads': []
                }
                comments.append(comment_data)
                logger.debug(f"🔍 임시 말풍선 추가 (ID 없음)")
            
            # 최대 개수 초과 시 오래된 것부터 제거
            if len(comments) > max_comments:
                comments = comments[-max_comments:]
            
            # Redis에 저장 (TTL: 24시간)
            await self.redis_client.setex(
                key,
                86400,  # 24시간
                json.dumps(comments, ensure_ascii=False, default=str)
            )
            logger.info(f"✅ 말풍선 Redis 저장: canvas_id={canvas_id}, layer_id={layer_id}, layer_comment_id={layer_comment_id}")
        except Exception as e:
            logger.error(f"❌ 말풍선 Redis 저장 실패: {e}")
            import traceback
            logger.error(traceback.format_exc())

    async def get_canvas_comments(self, canvas_id: int, layer_id: int) -> Optional[List[Dict[str, Any]]]:
        """
        레이어의 말풍선 목록 조회
        
        Args:
            canvas_id: 캔버스 ID
            layer_id: 레이어 ID
            
        Returns:
            말풍선 목록 또는 None
        """
        if not self.redis_client:
            return None
        try:
            key = f"canvas:{canvas_id}:layers:{layer_id}:comments"
            data = await self.redis_client.get(key)
            return json.loads(data) if data else None
        except Exception as e:
            logger.error(f"❌ 말풍선 조회 실패: {e}")
            return None
    
    async def update_canvas_comment_position(self, canvas_id: int, layer_id: int, layer_comment_id: int, new_x: float, new_y: float) -> bool:
        """
        말풍선의 위치를 Redis에서 업데이트
        
        Args:
            canvas_id: 캔버스 ID
            layer_id: 레이어 ID
            layer_comment_id: 말풍선 ID
            new_x: 새로운 X 좌표
            new_y: 새로운 Y 좌표
            
        Returns:
            bool: 업데이트 성공 여부
        """
        if not self.redis_client:
            logger.warning(f"⚠️ Redis 클라이언트가 없습니다. canvas_id={canvas_id}, layer_id={layer_id}, layer_comment_id={layer_comment_id}")
            return False
        try:
            key = f"canvas:{canvas_id}:layers:{layer_id}:comments"
            data = await self.redis_client.get(key)
            comments = json.loads(data) if data else []
            
            if not comments:
                logger.debug(f"🔍 Redis에 말풍선이 없음: canvas_id={canvas_id}, layer_id={layer_id}, layer_comment_id={layer_comment_id}")
                return False
            
            # layer_comment_id로 말풍선 찾아서 위치 업데이트
            updated = False
            for comment in comments:
                if comment.get('layer_comment_id') == layer_comment_id:
                    comment['x'] = new_x
                    comment['y'] = new_y
                    updated = True
                    logger.debug(f"🔍 Redis 말풍선 위치 업데이트: layer_comment_id={layer_comment_id}, new_x={new_x}, new_y={new_y}")
                    break
            
            if updated:
                # Redis에 저장 (TTL: 24시간)
                await self.redis_client.setex(
                    key,
                    86400,  # 24시간
                    json.dumps(comments, ensure_ascii=False, default=str)
                )
                logger.info(f"✅ 말풍선 위치 Redis 업데이트: canvas_id={canvas_id}, layer_id={layer_id}, layer_comment_id={layer_comment_id}, new_x={new_x}, new_y={new_y}")
                return True
            else:
                logger.debug(f"🔍 Redis에서 말풍선을 찾을 수 없음 (이미 삭제되었거나 ID가 일치하지 않음): canvas_id={canvas_id}, layer_id={layer_id}, layer_comment_id={layer_comment_id}")
                return False
        except Exception as e:
            logger.error(f"❌ 말풍선 위치 Redis 업데이트 실패: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return False

    async def add_comment_thread_to_cache(self, canvas_id: int, layer_id: int, layer_comment_id: int, thread: Dict[str, Any]):
        """
        말풍선에 댓글(thread) 추가
        
        Args:
            canvas_id: 캔버스 ID
            layer_id: 레이어 ID
            layer_comment_id: 말풍선 ID
            thread: 댓글 데이터 (thread_id, user_id, content, timestamp 등)
        """
        if not self.redis_client:
            return
        try:
            key = f"canvas:{canvas_id}:layers:{layer_id}:comments"
            data = await self.redis_client.get(key)
            comments = json.loads(data) if data else []
            
            # 해당 말풍선 찾기
            comment_found = False
            for comment in comments:
                if comment.get('layer_comment_id') == layer_comment_id:
                    # threads 배열이 없으면 초기화
                    if 'threads' not in comment:
                        comment['threads'] = []
                    
                    # thread_id가 있으면 기존 thread 업데이트, 없으면 새로 추가
                    thread_id = thread.get('thread_id')
                    if thread_id:
                        thread_found = False
                        for i, t in enumerate(comment['threads']):
                            if t.get('thread_id') == thread_id:
                                # 기존 thread 업데이트
                                comment['threads'][i] = thread
                                thread_found = True
                                break
                        if not thread_found:
                            # 새 thread 추가
                            comment['threads'].append(thread)
                    else:
                        # thread_id가 없으면 임시 thread로 추가
                        comment['threads'].append(thread)
                    
                    comment_found = True
                    logger.debug(f"🔍 말풍선 댓글 추가/업데이트: layer_comment_id={layer_comment_id}, thread_id={thread_id}")
                    break
            
            if not comment_found:
                logger.warning(f"⚠️ 말풍선을 찾을 수 없음: layer_comment_id={layer_comment_id}")
                return
            
            # Redis에 저장
            await self.redis_client.setex(
                key,
                86400,  # 24시간
                json.dumps(comments, ensure_ascii=False, default=str)
            )
            logger.info(f"✅ 말풍선 댓글 Redis 저장: canvas_id={canvas_id}, layer_id={layer_id}, layer_comment_id={layer_comment_id}")
        except Exception as e:
            logger.error(f"❌ 말풍선 댓글 Redis 저장 실패: {e}")
            import traceback
            logger.error(traceback.format_exc())

    async def remove_canvas_comment(self, canvas_id: int, layer_id: int, layer_comment_id: int) -> bool:
        """
        말풍선을 Redis에서 제거
        
        Args:
            canvas_id: 캔버스 ID
            layer_id: 레이어 ID
            layer_comment_id: 말풍선 ID
            
        Returns:
            bool: 삭제 성공 여부
        """
        if not self.redis_client:
            logger.warning(f"⚠️ Redis 클라이언트가 없습니다. canvas_id={canvas_id}, layer_id={layer_id}, layer_comment_id={layer_comment_id}")
            return False
        try:
            key = f"canvas:{canvas_id}:layers:{layer_id}:comments"
            data = await self.redis_client.get(key)
            comments = json.loads(data) if data else []
            
            if not comments:
                logger.debug(f"🔍 Redis에 말풍선이 없음: canvas_id={canvas_id}, layer_id={layer_id}, layer_comment_id={layer_comment_id}")
                return False
            
            # layer_comment_id로 말풍선 찾아서 제거
            original_count = len(comments)
            comments = [
                c for c in comments 
                if c.get('layer_comment_id') != layer_comment_id
            ]
            
            if len(comments) < original_count:
                # 말풍선이 제거되었으면 Redis에 저장
                await self.redis_client.setex(
                    key,
                    86400,  # 24시간
                    json.dumps(comments, ensure_ascii=False, default=str)
                )
                logger.info(f"✅ 말풍선 Redis 삭제: canvas_id={canvas_id}, layer_id={layer_id}, layer_comment_id={layer_comment_id}, 삭제 전: {original_count}개, 삭제 후: {len(comments)}개")
                return True
            else:
                logger.debug(f"🔍 Redis에서 말풍선을 찾을 수 없음 (이미 삭제되었거나 ID가 일치하지 않음): canvas_id={canvas_id}, layer_id={layer_id}, layer_comment_id={layer_comment_id}")
                return False
        except Exception as e:
            logger.error(f"❌ 말풍선 Redis 삭제 실패: {e}")
            return False

    async def update_comment_id(self, canvas_id: int, layer_id: int, temp_data: Dict[str, Any], actual_id: int) -> bool:
        """
        Redis에 저장된 임시 말풍선의 ID를 실제 layer_comment_id로 업데이트
        
        Args:
            canvas_id: 캔버스 ID
            layer_id: 레이어 ID
            temp_data: 임시 말풍선 데이터 (x, y, creator_id 등으로 매칭)
            actual_id: 실제 layer_comment_id
            
        Returns:
            bool: 업데이트 성공 여부
        """
        if not self.redis_client:
            logger.warning(f"⚠️ Redis 클라이언트가 없습니다. canvas_id={canvas_id}, layer_id={layer_id}")
            return False
        try:
            key = f"canvas:{canvas_id}:layers:{layer_id}:comments"
            data = await self.redis_client.get(key)
            comments = json.loads(data) if data else []
            
            if not comments:
                logger.debug(f"🔍 Redis에 말풍선이 없음: canvas_id={canvas_id}, layer_id={layer_id}")
                return False
            
            # x, y, creator_id, timestamp로 임시 말풍선 찾기
            updated = False
            for comment in comments:
                if (comment.get('layer_comment_id') is None and  # ID가 없어야 함
                    comment.get('x') == temp_data.get('x') and
                    comment.get('y') == temp_data.get('y') and
                    comment.get('creator_id') == temp_data.get('creator_id') and
                    abs((datetime.fromisoformat(comment.get('timestamp', '').replace('Z', '+00:00')) - 
                         datetime.fromisoformat(temp_data.get('timestamp', '').replace('Z', '+00:00'))).total_seconds()) < 5):  # 5초 이내
                    comment['layer_comment_id'] = actual_id
                    updated = True
                    logger.debug(f"🔍 Redis 말풍선 ID 업데이트: x={comment.get('x')}, y={comment.get('y')} → layer_comment_id={actual_id}")
                    break
            
            if updated:
                # 업데이트된 말풍선 목록을 Redis에 저장
                await self.redis_client.setex(
                    key,
                    86400,  # 24시간
                    json.dumps(comments, ensure_ascii=False, default=str)
                )
                logger.info(f"✅ Redis 말풍선 ID 업데이트 완료: canvas_id={canvas_id}, layer_id={layer_id}, actual_id={actual_id}")
                return True
            else:
                logger.debug(f"🔍 임시 말풍선을 찾을 수 없음: canvas_id={canvas_id}, layer_id={layer_id}")
                return False
        except Exception as e:
            logger.error(f"❌ Redis 말풍선 ID 업데이트 실패: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return False


_redis_service: Optional[RedisService] = None

def get_redis_service() -> RedisService:
    global _redis_service
    if _redis_service is None:
        _redis_service = RedisService()
    return _redis_service

async def init_redis():
    service = get_redis_service()
    await service.connect()

async def close_redis():
    service = get_redis_service()
    await service.close()



