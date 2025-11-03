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



