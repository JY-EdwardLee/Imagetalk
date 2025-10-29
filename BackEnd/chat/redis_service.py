"""
Redis 서비스
============

Redis 캐시 및 세션 관리를 위한 서비스입니다.
"""

import json
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
from dotenv import load_dotenv
import os
import redis.asyncio as redis
import logging

logger = logging.getLogger(__name__)

# .env 파일에서 환경 변수 로드
load_dotenv()

# Redis 설정
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", None)
REDIS_DB = int(os.getenv("REDIS_DB", "0"))


class RedisService:
    """Redis 서비스 클래스"""
    
    def __init__(self):
        self.redis_client: Optional[redis.Redis] = None
        
    async def connect(self):
        """Redis 연결 (배포 환경 안정성을 위한 설정)"""
        try:
            self.redis_client = redis.Redis(
                host=REDIS_HOST,
                port=REDIS_PORT,
                password=REDIS_PASSWORD,
                db=REDIS_DB,
                decode_responses=True,
                socket_connect_timeout=5,  # 연결 타임아웃 5초
                socket_timeout=5,          # 소켓 타임아웃 5초
                retry_on_timeout=True,     # 타임아웃 시 재시도
                health_check_interval=30   # 헬스 체크 간격 30초
            )
            
            # 연결 테스트
            await self.redis_client.ping()
            logger.info(f"✅ Redis 연결 성공: {REDIS_HOST}:{REDIS_PORT}")
            
        except Exception as e:
            logger.error(f"❌ Redis 연결 실패: {e}")
            # 배포 환경에서는 Redis 연결 실패해도 서비스 계속 실행
            logger.warning("⚠️ Redis 연결 실패했지만 서비스를 계속 실행합니다.")
            self.redis_client = None
    
    async def close(self):
        """Redis 연결 종료"""
        if self.redis_client:
            await self.redis_client.close()
            logger.info("✅ Redis 연결 종료")
    
    # ============ 채팅 메시지 캐시 ============
    
    async def cache_recent_messages(self, project_id: int, messages: List[Dict[str, Any]], ttl: int = 3600):
        """
        최근 메시지를 캐시에 저장
        
        Args:
            project_id: 프로젝트 ID
            messages: 메시지 리스트
            ttl: 캐시 유효 시간 (초)
        """
        if not self.redis_client:
            return
            
        try:
            key = f"chat:messages:{project_id}"
            await self.redis_client.setex(
                key,
                ttl,
                json.dumps(messages, ensure_ascii=False, default=str)
            )
            logger.info(f"✅ 최근 메시지 캐시 저장: {key}")
        except Exception as e:
            logger.error(f"❌ 메시지 캐시 저장 실패: {e}")
    
    async def get_recent_messages(self, project_id: int) -> Optional[List[Dict[str, Any]]]:
        """
        최근 메시지를 캐시에서 조회
        
        Args:
            project_id: 프로젝트 ID
            
        Returns:
            메시지 리스트 또는 None
        """
        if not self.redis_client:
            return None
            
        try:
            key = f"chat:messages:{project_id}"
            data = await self.redis_client.get(key)
            
            if data:
                messages = json.loads(data)
                logger.info(f"✅ 최근 메시지 캐시 조회: {key}")
                return messages
            else:
                return None
                
        except Exception as e:
            logger.error(f"❌ 메시지 캐시 조회 실패: {e}")
            return None
    
    async def add_message_to_cache(self, project_id: int, message: Dict[str, Any], max_messages: int = 100):
        """
        캐시에 새 메시지 추가 (리스트 최대 길이 유지)
        
        Args:
            project_id: 프로젝트 ID
            message: 메시지 데이터
            max_messages: 최대 메시지 수
        """
        if not self.redis_client:
            logger.warning("⚠️ Redis 클라이언트가 연결되지 않았습니다.")
            return
            
        try:
            key = f"chat:messages:{project_id}"
            messages_data = await self.redis_client.get(key)
            
            if messages_data:
                messages = json.loads(messages_data)
            else:
                messages = []
            
            # 새 메시지 추가
            messages.append(message)
            
            # 최대 길이 유지
            if len(messages) > max_messages:
                messages = messages[-max_messages:]
            
            # 캐시 갱신
            await self.redis_client.setex(
                key,
                3600,  # 1시간
                json.dumps(messages, ensure_ascii=False, default=str)
            )
            logger.info(f"✅ 메시지 캐시 추가: {key}")
            
        except Exception as e:
            logger.error(f"❌ 메시지 캐시 추가 실패: {e}")
            # Redis 오류는 치명적이지 않으므로 계속 진행
    
    # ============ 온라인 사용자 관리 ============
    
    async def set_user_online(self, user_id: int, project_id: int, ttl: int = 300):
        """
        사용자 온라인 상태 설정
        
        Args:
            user_id: 사용자 ID
            project_id: 프로젝트 ID
            ttl: 유효 시간 (초, 기본 5분)
        """
        if not self.redis_client:
            return
            
        try:
            key = f"online:user:{user_id}:project:{project_id}"
            await self.redis_client.setex(
                key,
                ttl,
                "1"
            )
            logger.info(f"✅ 사용자 온라인 설정: {user_id} in {project_id}")
        except Exception as e:
            logger.error(f"❌ 온라인 상태 설정 실패: {e}")
    
    async def set_user_offline(self, user_id: int, project_id: int):
        """
        사용자 오프라인 상태 설정
        
        Args:
            user_id:整體ID
            project_id: 프로젝트 ID
        """
        if not self.redis_client:
            return
            
        try:
            key = f"online:user:{user_id}:project:{project_id}"
            await self.redis_client.delete(key)
            logger.info(f"✅ 사용자 오프라인 설정: {user_id} from {project_id}")
        except Exception as e:
            logger.error(f"❌ 오프라인 상태 설정 실패: {e}")
    
    async def get_online_users(self, project_id: int) -> List[int]:
        """
        프로젝트의 온라인 사용자 목록 조회
        
        Args:
            project_id: 프로젝트 ID
            
        Returns:
            온라인 사용자 ID 리스트
        """
        if not self.redis_client:
            return []
            
        try:
            pattern = f"online:user:*:project:{project_id}"
            keys = await self.redis_client.keys(pattern)
            
            # user_id 추출
            user_ids = []
            for key in keys:
                parts = key.split(":")
                if len(parts) >= 3:
                    user_id = parts[2]
                    user_ids.append(int(user_id))
            
            logger.info(f"✅ 온라인 사용자 조회: {project_id} - {len(user_ids)}명")
            return user_ids
            
        except Exception as e:
            logger.error(f"❌ 온라인 사용자 조회 실패: {e}")
            return []
    
    # ============ WebSocket 연결 관리 ============
    
    async def store_connection(self, connection_id: str, user_id: int, project_id: int, ttl: int = 3600):
        """
        WebSocket 연결 정보 저장
        
        Args:
            connection_id: 연결 ID
            user_id: 사용자 ID
            project_id: 프로젝트 ID
            ttl: 유효 시간 (초)
        """
        if not self.redis_client:
            return
            
        try:
            key = f"connection:{connection_id}"
            data = {
                "user_id": user_id,
                "project_id": project_id,
                "connected_at": datetime.now().isoformat()
            }
            
            await self.redis_client.setex(
                key,
                ttl,
                json.dumps(data, ensure_ascii=False, default=str)
            )
            logger.info(f"✅ 연결 정보 저장: {connection_id}")
        except Exception as e:
            logger.error(f"❌ 연결 정보 저장 실패: {e}")
    
    async def get_connection(self, connection_id: str) -> Optional[Dict[str, Any]]:
        """
        WebSocket 연결 정보 조회
        
        Args:
            connection_id: 연결 ID
            
        Returns:
            연결 정보 또는 None
        """
        if not self.redis_client:
            return None
            
        try:
            key = f"connection:{connection_id}"
            data = await self.redis_client.get(key)
            
            if data:
                return json.loads(data)
            else:
                return None
                
        except Exception as e:
            logger.error(f"❌ 연결 정보 조회 실패: {e}")
            return None
    
    async def remove_connection(self, connection_id: str):
        """WebSocket 연결 정보 삭제"""
        if not self.redis_client:
            return
            
        try:
            key = f"connection:{connection_id}"
            await self.redis_client.delete(key)
            logger.info(f"✅ 연결 정보 삭제: {connection_id}")
        except Exception as e:
            logger.error(f"❌ 연결 정보 삭제 실패: {e}")
    
    # ============ 통계 ============
    
    async def increment_message_count(self, project_id: int):
        """
        프로젝트별 메시지 수 증가
        
        Args:
            project_id: 프로젝트 ID
        """
        if not self.redis_client:
            return
            
        try:
            key = f"stats:messages:{project_id}"
            await self.redis_client.incr(key)
            logger.info(f"✅ 메시지 수 증가: {project_id}")
        except Exception as e:
            logger.error(f"❌ 메시지 수 증가 실패: {e}")
    
    async def get_message_count(self, project_id: int) -> int:
        """
        프로젝트별 메시지 수 조회
        
        Args:
            project_id: 프로젝트 ID
            
        Returns:
            메시지 수
        """
        if not self.redis_client:
            return 0
            
        try:
            key = f"stats:messages:{project_id}"
            count = await self.redis_client.get(key)
            return int(count) if count else 0
        except Exception as e:
            logger.error(f"❌ 메시지 수 조회 실패: {e}")
            return 0


# 전역 Redis 서비스 인스턴스
_redis_service: Optional[RedisService] = None


def get_redis_service() -> RedisService:
    """Redis 서비스 인스턴스 반환"""
    global _redis_service
    if _redis_service is None:
        _redis_service = RedisService()
    return _redis_service


async def init_redis():
    """Redis 초기화 (배포 환경 안정성을 위한 설정)"""
    try:
        service = get_redis_service()
        await service.connect()
    except Exception as e:
        logger.error(f"❌ Redis 초기화 실패: {e}")
        # Redis 초기화 실패해도 서비스는 계속 실행
        logger.warning("⚠️ Redis 초기화 실패했지만 서비스를 계속 실행합니다.")


async def close_redis():
    """Redis 연결 종료"""
    try:
        service = get_redis_service()
        await service.close()
    except Exception as e:
        logger.error(f"❌ Redis 종료 실패: {e}")

