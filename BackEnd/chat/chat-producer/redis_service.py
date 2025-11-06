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
            await self.redis_client.ping()
            logger.info(f"✅ Redis 연결 성공: {REDIS_HOST}:{REDIS_PORT}")
        except Exception as e:
            logger.error(f"❌ Redis 연결 실패: {e}")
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



