"""
Kafka Consumer ?œë¹„??
====================

Kafka?ì„œ ë©”ì‹œì§€ë¥??˜ì‹ ?˜ëŠ” ?œë¹„?¤ìž…?ˆë‹¤.
"""

from kafka import KafkaConsumer
from fastapi import HTTPException
from core.kafka_config import (
    KAFKA_BROKER_URL,
    KAFKA_TOPIC_CHAT,
    KAFKA_TOPIC_USER_EVENTS,
    KAFKA_CONSUMER_GROUP_ID,
    KAFKA_CONSUMER_CLIENT_ID,
    KAFKA_CONSUMER_AUTO_OFFSET_RESET,
    KAFKA_CONSUMER_ENABLE_AUTO_COMMIT,
    KAFKA_CONSUMER_SESSION_TIMEOUT_MS,
    KAFKA_CONSUMER_HEARTBEAT_INTERVAL_MS
)
from db.database import AsyncSessionLocal
from models.message import Message as MessageModel, MessageType
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
import json
import asyncio
import logging
from typing import Dict, Any, Optional
from datetime import datetime

# ë¡œê¹… ?¤ì •
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class KafkaConsumerService:
    """
    ì±„íŒ… ?œë¹„?¤ìš© Kafka Consumer ?´ëž˜??
    
    ???´ëž˜?¤ëŠ” ì±„íŒ… ?œë¹„?¤ì—??ë°œìƒ?˜ëŠ” ëª¨ë“  ?´ë²¤?¸ë? Kafkaë¡œë????˜ì‹ ?©ë‹ˆ??
    
    ì£¼ìš” ê¸°ëŠ¥:
    - ì±„íŒ… ë©”ì‹œì§€ ?˜ì‹  ë°?ì²˜ë¦¬
    - ?¬ìš©???´ë²¤???˜ì‹  ë°?ì²˜ë¦¬ (?…ìž¥/?´ìž¥)
    - ?œìŠ¤???´ë²¤???˜ì‹  ë°?ì²˜ë¦¬ (?Œë¦¼, ê³µì?)
    - ?°ê²° ?íƒœ ê´€ë¦?
    """
    
    def __init__(self):
        """
        Kafka Consumer ì´ˆê¸°??
        
        Kafka Consumerë¥??ì„±?˜ê³  ?°ê²°???¤ì •?©ë‹ˆ??
        """
        self.consumer = None
        self.running = False
        self.stats = {
            "total_processed": 0,
            "chat_messages": 0,
            "user_events": 0,
            "system_events": 0,
            "errors": 0,
            "last_processed": None
        }
    
    def _json_deserializer(self, message):
        """
        JSON ë©”ì‹œì§€ ??§?¬í™”
        
        Args:
            message: ?˜ì‹ ??ë©”ì‹œì§€
            
        Returns:
            dict: ??§?¬í™”??ë©”ì‹œì§€ ?°ì´??
        """
        if message is None:
            return None
        try:
            return json.loads(message.decode('utf-8'))
        except Exception as e:
            # logger.error(f"??JSON ??§?¬í™” ?¤íŒ¨: {e}")
            return None
    
    async def start_consumer(self):
        """
        Kafka Consumer ?œìž‘
        
        Consumerë¥??œìž‘?˜ê³  ë©”ì‹œì§€ ì²˜ë¦¬ë¥??œìž‘?©ë‹ˆ??
        """
        try:
            # Kafka Consumer ?ì„±
            self.consumer = KafkaConsumer(
                KAFKA_TOPIC_CHAT,
                KAFKA_TOPIC_USER_EVENTS,
                bootstrap_servers=KAFKA_BROKER_URL,
                group_id=KAFKA_CONSUMER_GROUP_ID,
                client_id=KAFKA_CONSUMER_CLIENT_ID,
                auto_offset_reset=KAFKA_CONSUMER_AUTO_OFFSET_RESET,
                enable_auto_commit=KAFKA_CONSUMER_ENABLE_AUTO_COMMIT,
                value_deserializer=self._json_deserializer,
                session_timeout_ms=KAFKA_CONSUMER_SESSION_TIMEOUT_MS,
                heartbeat_interval_ms=KAFKA_CONSUMER_HEARTBEAT_INTERVAL_MS
            )
            
            self.running = True
            # logger.info(f"??Kafka Consumer ?œìž‘ ?±ê³µ: {KAFKA_BROKER_URL}")
            # logger.info(f"?“¡ êµ¬ë… ? í”½: {KAFKA_TOPIC_CHAT}, {KAFKA_TOPIC_USER_EVENTS}, {KAFKA_TOPIC_SYSTEM_EVENTS}")
            
            # ë©”ì‹œì§€ ì²˜ë¦¬ ë£¨í”„ ?œìž‘
            await self._process_messages()
            
        except Exception as e:
            # logger.error(f"??Kafka Consumer ?œìž‘ ?¤íŒ¨: {e}")
            self.running = False
            raise HTTPException(status_code=500, detail=f"Kafka Consumer ?œìž‘ ?¤íŒ¨: {str(e)}")
    
    async def _process_messages(self):
        """
        ë©”ì‹œì§€ ì²˜ë¦¬ ë£¨í”„
        
        Kafkaë¡œë???ë©”ì‹œì§€ë¥??˜ì‹ ?˜ê³  ì²˜ë¦¬?©ë‹ˆ??
        """
        try:
            while self.running:
                try:
                    # ë©”ì‹œì§€ ?´ë§ (5ì´??€?„ì•„??
                    message_batch = self.consumer.poll(timeout_ms=5000)
                    
                    if message_batch:
                        for topic_partition, messages in message_batch.items():
                            for message in messages:
                                await self._handle_message(topic_partition.topic, message)
                    
                    # ì§§ì? ?€ê¸?(CPU ?¬ìš©??ì¡°ì ˆ)
                    await asyncio.sleep(0.1)
                    
                except Exception as e:
                    # logger.error(f"??ë©”ì‹œì§€ ?´ë§ ì¤??¤ë¥˜: {e}")
                    self.stats["errors"] += 1
                    await asyncio.sleep(1)  # ?¤ë¥˜ ??1ì´??€ê¸?
                    
        except Exception as e:
            # logger.error(f"??ë©”ì‹œì§€ ì²˜ë¦¬ ë£¨í”„ ?¤ë¥˜: {e}")
            self.stats["errors"] += 1
        finally:
            # logger.info("?›‘ ë©”ì‹œì§€ ì²˜ë¦¬ ë£¨í”„ ì¢…ë£Œ")
            pass
    
    async def _handle_message(self, topic: str, message):
        """
        ê°œë³„ ë©”ì‹œì§€ ì²˜ë¦¬
        
        Args:
            topic: ? í”½ ?´ë¦„
            message: ë©”ì‹œì§€ ê°ì²´
        """
        try:
            data = message.value
            
            if not data:
                return
            
            timestamp = datetime.now()
            
            # logger.info(f"?“¨ ë©”ì‹œì§€ ?˜ì‹ : {topic} - {data}")
            
            # ? í”½ë³?ë©”ì‹œì§€ ì²˜ë¦¬
            if topic == KAFKA_TOPIC_CHAT:
                await self._handle_chat_message(data)
                self.stats["chat_messages"] += 1
            elif topic == KAFKA_TOPIC_USER_EVENTS:
                await self._handle_user_event(data)
                self.stats["user_events"] += 1
            elif topic == KAFKA_TOPIC_SYSTEM_EVENTS:
                await self._handle_system_event(data)
                self.stats["system_events"] += 1
            
            # ?µê³„ ?…ë°?´íŠ¸
            self.stats["total_processed"] += 1
            self.stats["last_processed"] = timestamp.isoformat()
            
            # logger.info(f"??ë©”ì‹œì§€ ì²˜ë¦¬ ?„ë£Œ: {topic}")
            
        except Exception as e:
            # logger.error(f"??ë©”ì‹œì§€ ì²˜ë¦¬ ?¤íŒ¨: {e}")
            self.stats["errors"] += 1
    
    async def _handle_chat_message(self, data: Dict[str, Any]):
        """
        ì±„íŒ… ë©”ì‹œì§€ ì²˜ë¦¬
        
        Args:
            data: ë©”ì‹œì§€ ?°ì´??
        """
        try:
            logger.info(f"?’¬ ì±„íŒ… ë©”ì‹œì§€ ì²˜ë¦¬: {data}")
            
            # MySQL??ë©”ì‹œì§€ ?€??
            await self._save_message_to_mysql(data)
            
            # TODO: Redis ìºì‹œ ?…ë°?´íŠ¸
            # await self._update_redis_cache(data)
            
            # TODO: ?¤ì‹œê°??Œë¦¼ ?„ì†¡
            # await self._send_realtime_notification(data)
            
            # TODO: ë©”ì‹œì§€ ë¶„ì„ (?¤íŒ¸ ?„í„°ë§? ?¤ì›Œ??ì¶”ì¶œ ??
            # await self._analyze_message(data)
            
            self.stats["messages_processed"] += 1
            
        except Exception as e:
            logger.error(f"??ì±„íŒ… ë©”ì‹œì§€ ì²˜ë¦¬ ?¤íŒ¨: {e}")
            self.stats["errors"] += 1
    
    async def _save_message_to_mysql(self, data: Dict[str, Any]):
        """
        ì±„íŒ… ë©”ì‹œì§€ë¥?MySQL???€??
        
        Args:
            data: ë©”ì‹œì§€ ?°ì´??
        """
        try:
            user_id = data.get("user_id")
            project_id = data.get("room_id") or data.get("project_id")
            content = data.get("content")
            
            if not all([user_id, project_id, content]):
                logger.warning(f"? ï¸ ?„ìˆ˜ ?°ì´?°ê? ?„ë½?˜ì—ˆ?µë‹ˆ?? {data}")
                return
            
            # DB ?¸ì…˜ ?ì„±
            async with AsyncSessionLocal() as session:
                try:
                    # Message ëª¨ë¸ ?ì„±
                    message = MessageModel(
                        project_id=int(project_id),
                        sender_id=int(user_id),
                        content=content,
                        message_type=MessageType.TEXT
                    )
                    
                    # DB???€??
                    session.add(message)
                    await session.commit()
                    
                    logger.info(f"??ë©”ì‹œì§€ ?€???„ë£Œ: project_id={project_id}, sender_id={user_id}")
                    
                except Exception as e:
                    await session.rollback()
                    logger.error(f"??DB ?€???¤íŒ¨: {e}")
                    raise
                    
        except Exception as e:
            logger.error(f"??MySQL ë©”ì‹œì§€ ?€???¤íŒ¨: {e}")
    
    async def _handle_user_event(self, data: Dict[str, Any]):
        """
        ?¬ìš©???´ë²¤??ì²˜ë¦¬ (?…ìž¥/?´ìž¥ ??
        
        Args:
            data: ?´ë²¤???°ì´??
        """
        try:
            event_type = data.get("event_type", "unknown")
            user_id = data.get("user_id", "unknown")
            project_id = data.get("room_id", "unknown")  # room_id??project_id?€ ?™ì¼
            
            # logger.info(f"?‘¤ ?¬ìš©???´ë²¤??ì²˜ë¦¬: {event_type} - {user_id} ({project_id})")
            
            if event_type == "user_joined":
                await self._process_user_joined(data)
            elif event_type == "user_left":
                await self._process_user_left(data)
            
            # TODO: ?¬ìš©???œë™ ë¡œê·¸ ?€??
            # await self._log_user_activity(data)
            
        except Exception as e:
            # logger.error(f"???¬ìš©???´ë²¤??ì²˜ë¦¬ ?¤íŒ¨: {e}")
            self.stats["errors"] += 1
    
    async def _handle_system_event(self, data: Dict[str, Any]):
        """
        ?œìŠ¤???´ë²¤??ì²˜ë¦¬ (?Œë¦¼, ê³µì??¬í•­ ??
        
        Args:
            data: ?œìŠ¤???´ë²¤???°ì´??
        """
        try:
            event_type = data.get("event_type", "unknown")
            message = data.get("message", "")
            project_id = data.get("room_id")
            
            # logger.info(f"?”” ?œìŠ¤???´ë²¤??ì²˜ë¦¬: {event_type} - {message}")
            
            # TODO: ?œìŠ¤???Œë¦¼ ì²˜ë¦¬
            # await self._process_system_notification(data)
            
            # TODO: ê´€ë¦¬ìž ?Œë¦¼
            # await self._notify_administrators(data)
            
        except Exception as e:
            # logger.error(f"???œìŠ¤???´ë²¤??ì²˜ë¦¬ ?¤íŒ¨: {e}")
            self.stats["errors"] += 1
    
    async def _process_user_joined(self, data: Dict[str, Any]):
        """?¬ìš©???…ìž¥ ì²˜ë¦¬"""
        try:
            user_id = data.get("user_id")
            project_id = data.get("room_id")
            
            # logger.info(f"?‘‹ ?¬ìš©???…ìž¥: {user_id} ??{project_id}")
            
            # TODO: ?¬ìš©???¨ë¼???íƒœ ?…ë°?´íŠ¸
            # await self._update_user_online_status(user_id, True)
            
            # TODO: ?„ë¡œ?íŠ¸(ì±„íŒ…ë°? ?¬ìš©?????…ë°?´íŠ¸
            # await self._update_project_user_count(project_id)
            
        except Exception as e:
            # logger.error(f"???¬ìš©???…ìž¥ ì²˜ë¦¬ ?¤íŒ¨: {e}")
            pass
    
    async def _process_user_left(self, data: Dict[str, Any]):
        """?¬ìš©???´ìž¥ ì²˜ë¦¬"""
        try:
            user_id = data.get("user_id")
            project_id = data.get("room_id")
            
            # logger.info(f"?‘‹ ?¬ìš©???´ìž¥: {user_id} ??{project_id}")
            
            # TODO: ?¬ìš©???¤í”„?¼ì¸ ?íƒœ ?…ë°?´íŠ¸
            # await self._update_user_online_status(user_id, False)
            
            # TODO: ?„ë¡œ?íŠ¸(ì±„íŒ…ë°? ?¬ìš©?????…ë°?´íŠ¸
            # await self._update_project_user_count(project_id)
            
        except Exception as e:
            # logger.error(f"???¬ìš©???´ìž¥ ì²˜ë¦¬ ?¤íŒ¨: {e}")
            pass
    
    async def stop_consumer(self):
        """
        Kafka Consumer ì¤‘ì?
        
        Consumerë¥??ˆì „?˜ê²Œ ì¤‘ì??©ë‹ˆ??
        """
        try:
            self.running = False
            
            if self.consumer:
                self.consumer.close()
                # logger.info("??Kafka Consumer ?°ê²° ì¢…ë£Œ")
            
            # logger.info("?›‘ Kafka Consumerê°€ ì¤‘ì??˜ì—ˆ?µë‹ˆ??")
            
        except Exception as e:
            # logger.error(f"??Kafka Consumer ì¢…ë£Œ ?¤íŒ¨: {e}")
            pass
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Consumer ?µê³„ ë°˜í™˜
        
        Returns:
            Dict[str, Any]: Consumer ?µê³„ ?•ë³´
        """
        return {
            "status": "running" if self.running else "stopped",
            "stats": self.stats,
            "kafka_broker": KAFKA_BROKER_URL,
            "topics": [KAFKA_TOPIC_CHAT, KAFKA_TOPIC_USER_EVENTS, KAFKA_TOPIC_SYSTEM_EVENTS]
        }

# ?„ì—­ Consumer ?¸ìŠ¤?´ìŠ¤
_kafka_consumer = None

def get_chat_consumer():
    """
    Kafka Consumer Service ?±ê????¸ìŠ¤?´ìŠ¤ ë°˜í™˜
    
    Returns:
        KafkaConsumerService: Consumer Service ?¸ìŠ¤?´ìŠ¤
    """
    global _kafka_consumer
    if _kafka_consumer is None:
        _kafka_consumer = KafkaConsumerService()
    return _kafka_consumer

async def stop_chat_consumer():
    """
    Kafka Consumer Service ?°ê²° ì¢…ë£Œ
    """
    global _kafka_consumer
    if _kafka_consumer:
        await _kafka_consumer.stop_consumer()
        _kafka_consumer = None
