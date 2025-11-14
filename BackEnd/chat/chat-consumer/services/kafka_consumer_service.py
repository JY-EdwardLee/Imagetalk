"""
Kafka Consumer 서비스
====================

Kafka에서 메시지를 수신하는 서비스입니다.
"""

from kafka import KafkaConsumer
from fastapi import HTTPException
from core.kafka_config import (
    KAFKA_BROKER_URL,
    KAFKA_TOPIC_CHAT,
    KAFKA_TOPIC_USER_EVENTS,
    KAFKA_TOPIC_CANVAS,
    KAFKA_TOPIC_USER_EVENTS_TOPIC,
    KAFKA_CONSUMER_GROUP_ID,
    KAFKA_CONSUMER_CLIENT_ID,
    KAFKA_CONSUMER_AUTO_OFFSET_RESET,
    KAFKA_CONSUMER_ENABLE_AUTO_COMMIT,
    KAFKA_CONSUMER_SESSION_TIMEOUT_MS,
    KAFKA_CONSUMER_HEARTBEAT_INTERVAL_MS
)
import sys
from pathlib import Path

# BackEnd 디렉토리를 Python path에 추가
project_root = Path(__file__).parent.parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from db.database import AsyncSessionLocal
from models.message import Message as MessageModel
# ⚠️ 이미지 메시지는 chat-producer에서 직접 처리하므로 더 이상 필요 없음
# from models.canvas import MediaFile, CanvasRoom, CanvasLayer
from models.project import ProjectMember, Project, ProjectInvite, MemberRole
from models.user import User
from sqlalchemy import select, update, delete, and_, or_, func
from sqlalchemy.ext.asyncio import AsyncSession
import json
import asyncio
import logging
from typing import Dict, Any, Optional
import base64
import httpx
from kafka import KafkaProducer
from core.config import settings
from core.kafka_config import KAFKA_BROKER_URL
import os
from datetime import datetime

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class KafkaConsumerService:
    """
    채팅 서비스용 Kafka Consumer 클래스
    
    이 클래스는 채팅 서비스에서 발생하는 모든 이벤트를 Kafka로부터 수신합니다.
    
    주요 기능:
    - 채팅 메시지 수신 및 처리
    - 사용자 이벤트 수신 및 처리 (입장/퇴장)
    - 시스템 이벤트 수신 및 처리 (알림, 공지 등)
    - 연결 상태 관리
    """
    
    def __init__(self):
        """
        Kafka Consumer 초기화
        
        Kafka Consumer를 생성하고 연결을 설정합니다.
        """
        self.consumer = None
        self.running = False
        # 고유 인스턴스 ID 생성 (로그 추적용)
        import uuid
        self.instance_id = str(uuid.uuid4())[:8]
        self.stats = {
            "total_processed": 0,
            "chat_messages": 0,
            "user_events": 0,
            "system_events": 0,
            "errors": 0,
            "last_processed": None
        }
        self._processed_message_ids = set()  # 처리된 message_id 추적 (중복 처리 방지)
        self._processed_message_keys = {}  # 처리된 메시지 키 추적 (중복 처리 방지): {(user_id, project_id, content): timestamp}
        self._consecutive_errors = 0  # 연속 오류 카운트
    
    def _json_deserializer(self, message):
        """
        JSON 메시지 역직렬화
        
        Args:
            message: 수신된 메시지
            
        Returns:
            dict: 역직렬화된 메시지 데이터
        """
        if message is None:
            return None
        try:
            return json.loads(message.decode('utf-8'))
        except Exception as e:
            logger.error(f"❌ JSON 역직렬화 실패: {e}")
            return None
    
    async def start_consumer(self):
        """
        Kafka Consumer 시작
        
        Consumer를 시작하고 메시지 처리를 시작합니다.
        """
        # 이미 실행 중이면 중복 실행 방지
        if self.running:
            logger.warning("⚠️ Kafka Consumer가 이미 실행 중입니다. 중복 실행을 방지합니다.")
            return
        
        try:
            # Kafka Consumer 생성 (Windows 호환성을 위해 재시도 로직 추가)
            import time
            max_retries = 3
            retry_count = 0
            consumer_created = False
            
            while retry_count < max_retries and not consumer_created:
                try:
                    logger.info(f"🔄 Kafka Consumer 생성 시도 {retry_count + 1}/{max_retries}...")
                    self.consumer = KafkaConsumer(
                        KAFKA_TOPIC_CHAT,
                        KAFKA_TOPIC_USER_EVENTS,
                        KAFKA_TOPIC_CANVAS,
                        KAFKA_TOPIC_USER_EVENTS_TOPIC,
                        bootstrap_servers=KAFKA_BROKER_URL,
                        group_id=KAFKA_CONSUMER_GROUP_ID,
                        client_id=KAFKA_CONSUMER_CLIENT_ID,
                        auto_offset_reset=KAFKA_CONSUMER_AUTO_OFFSET_RESET,
                        enable_auto_commit=KAFKA_CONSUMER_ENABLE_AUTO_COMMIT,
                        value_deserializer=self._json_deserializer,
                        session_timeout_ms=KAFKA_CONSUMER_SESSION_TIMEOUT_MS,
                        heartbeat_interval_ms=KAFKA_CONSUMER_HEARTBEAT_INTERVAL_MS,
                        api_version=(2, 6, 0)  # 명시적 API 버전 지정 (Windows 호환성)
                    )
                    consumer_created = True
                    logger.info(f"✅ Kafka Consumer 생성 성공: {KAFKA_BROKER_URL}")
                except Exception as create_error:
                    retry_count += 1
                    error_msg = str(create_error)
                    logger.warning(f"⚠️ Kafka Consumer 생성 실패 (시도 {retry_count}/{max_retries}): {error_msg}")
                    if retry_count < max_retries:
                        wait_time = retry_count * 2  # 2초, 4초, 6초 대기
                        logger.info(f"⏳ {wait_time}초 후 재시도...")
                        time.sleep(wait_time)
                    else:
                        logger.error(f"❌ Kafka Consumer 생성 최종 실패: {error_msg}")
                        import traceback
                        logger.error(traceback.format_exc())
                        raise
            
            if not consumer_created:
                raise Exception("Kafka Consumer 생성 실패: 최대 재시도 횟수 초과")
            
            logger.info(f"✅ Kafka Consumer 시작 성공: {KAFKA_BROKER_URL}")
            logger.info(f"📡 구독 토픽: {KAFKA_TOPIC_CHAT}, {KAFKA_TOPIC_USER_EVENTS}, {KAFKA_TOPIC_CANVAS}, {KAFKA_TOPIC_USER_EVENTS_TOPIC}")
            logger.info(f"📡 Consumer Group ID: {KAFKA_CONSUMER_GROUP_ID}")
            logger.info(f"📡 Client ID: {KAFKA_CONSUMER_CLIENT_ID}")
            logger.info(f"📡 Instance ID: {self.instance_id}")
            logger.info(f"📡 Auto Offset Reset: {KAFKA_CONSUMER_AUTO_OFFSET_RESET} (최신 메시지만 수신)")
            
            # Consumer 그룹 조인 트리거 (poll을 호출해야 그룹 조인이 시작됨)
            logger.info("⏳ Kafka 그룹 조인 시작...")
            try:
                # poll을 여러 번 호출하여 그룹 조인 완료 보장 (Windows 호환성을 위해 예외 처리 강화)
                for i in range(3):
                    try:
                        logger.info(f"🔄 초기 poll 시도 {i+1}/3...")
                        self.consumer.poll(timeout_ms=1000)
                        logger.info(f"✅ 초기 poll {i+1}/3 완료")
                        time.sleep(0.5)
                    except Exception as poll_error:
                        logger.warning(f"⚠️ 초기 poll 실패 (시도 {i+1}/3): {poll_error}")
                        if i < 2:  # 마지막 시도가 아니면 대기
                            time.sleep(1)
                logger.info("✅ 초기 poll 완료")
            except Exception as e:
                logger.warning(f"⚠️ 초기 poll 실패 (무시하고 계속 진행): {e}")
                import traceback
                logger.debug(traceback.format_exc())
            
            # Consumer가 파티션 할당을 받을 때까지 대기 (재시도 방식)
            # ⚠️ 중요: 파티션이 할당되지 않아도 메시지가 오면 자동으로 할당됨
            # 따라서 짧은 시간만 대기하고, 실제로는 메시지 처리 루프에서 poll()을 계속 호출하면 됨
            logger.info("⏳ 파티션 할당 대기 중...")
            logger.info(f"🔍 현재 할당된 파티션 확인: {self.consumer.assignment()}")
            
            # 최대 5초 동안만 파티션 할당 대기 (메시지가 오면 자동으로 할당됨)
            max_wait = 5
            wait_count = 0
            assigned_partitions = None
            last_assigned_count = 0
            
            while wait_count < max_wait:
                # poll()을 호출하여 메시지가 오면 파티션이 자동으로 할당되도록 함
                try:
                    message_batch = self.consumer.poll(timeout_ms=1000)
                    if message_batch:
                        logger.info(f"✅ 메시지 수신으로 파티션 자동 할당됨: {len(message_batch)}개 파티션")
                        # 메시지가 있으면 나중에 처리하도록 저장 (지금은 파티션 할당 확인만)
                except Exception as poll_error:
                    logger.debug(f"⚠️ poll 중 오류 (무시): {poll_error}")
                
                assigned_partitions = self.consumer.assignment()
                if assigned_partitions:
                    current_count = len(assigned_partitions)
                    # 파티션 할당이 변경되었거나 안정화되었는지 확인
                    if current_count != last_assigned_count:
                        logger.info(f"✅ 할당된 파티션 ({current_count}개): {assigned_partitions}")
                        last_assigned_count = current_count
                        
                        # 각 파티션의 토픽 확인
                        for tp in assigned_partitions:
                            logger.info(f"   - {tp.topic}[{tp.partition}]")
                        
                        # 파티션 할당이 완료되었으면 바로 진행
                        break
                else:
                    if wait_count % 2 == 0:  # 2초마다 로그
                        logger.info(f"⏳ 파티션 할당 대기 중... ({wait_count}/{max_wait}초) - 메시지가 오면 자동 할당됩니다")
                wait_count += 1
            
            if not assigned_partitions:
                logger.warning(f"⚠️ {max_wait}초 동안 파티션 할당되지 않음 (정상일 수 있음)")
                logger.info(f"ℹ️ 메시지가 오면 자동으로 파티션이 할당됩니다. 메시지 처리 루프에서 계속 poll()을 호출합니다.")
            else:
                logger.info(f"✅ 파티션 할당 완료: {len(assigned_partitions)}개 파티션")
                # canvas-events 토픽의 모든 파티션이 할당되었는지 확인
                canvas_partitions = [tp for tp in assigned_partitions if tp.topic == KAFKA_TOPIC_CANVAS]
                if canvas_partitions:
                    partition_numbers = [p.partition for p in canvas_partitions]
                    logger.info(f"🎨 canvas-events 할당된 파티션: {partition_numbers}")
                    if len(partition_numbers) == 1:
                        logger.warning(f"⚠️ canvas-events 파티션 1개만 할당됨: {partition_numbers[0]}")
                        logger.warning(f"⚠️ 다른 파티션(예: 파티션 0, 2)에 메시지가 전송되면 받을 수 없습니다!")
                        logger.warning(f"⚠️ 해결: Consumer Group ID를 변경하거나 Kafka 토픽 파티션 수를 확인하세요.")
                else:
                    logger.warning(f"⚠️ canvas-events 파티션이 할당되지 않았습니다!")
            
            # Consumer offset을 최신으로 설정 (과거 메시지 무시)
            # ⚠️ 주의: 'latest' 모드에서는 이미 offset이 끝에 있으면 새로운 메시지만 받을 수 있습니다
            # 파티션이 할당되지 않았거나 offset이 끝에 있으면 메시지를 받지 못할 수 있습니다
            try:
                if assigned_partitions:
                    logger.info("📡 Consumer offset을 최신으로 설정 중...")
                    for tp in assigned_partitions:
                        try:
                            # 파티션의 최신 offset 조회
                            end_offsets = self.consumer.end_offsets([tp])
                            end_pos = end_offsets.get(tp, -1)
                            current_pos = self.consumer.position(tp)
                            
                            logger.info(f"📊 {tp.topic}[{tp.partition}]: current_offset={current_pos}, end_offset={end_pos}")
                            
                            if end_pos > 0:
                                # 최신 offset으로 이동 (새로운 메시지만 받도록)
                                self.consumer.seek(tp, end_pos)
                                logger.info(f"✅ {tp.topic}[{tp.partition}] offset을 {end_pos}로 설정 (최신 메시지부터 수신)")
                            else:
                                logger.warning(f"⚠️ {tp.topic}[{tp.partition}] end_offset이 0입니다. 아직 메시지가 없을 수 있습니다.")
                        except Exception as e:
                            logger.warning(f"⚠️ {tp} offset 설정 실패: {e}")
                else:
                    logger.warning("⚠️ 파티션이 할당되지 않아 offset을 설정할 수 없습니다. 메시지가 오면 자동으로 할당됩니다.")
            except Exception as e:
                logger.warning(f"⚠️ Consumer offset 설정 실패 (계속 진행): {e}")
            
            # 메시지 처리 루프 시작 전에 running 플래그 설정
            self.running = True
            logger.info("🔄 메시지 처리 루프 시작 준비 완료")
            # 메시지 처리 루프 시작
            await self._process_messages()
            
        except Exception as e:
            logger.error(f"❌ Kafka Consumer 시작 실패: {e}")
            import traceback
            logger.error(traceback.format_exc())
            self.running = False
            # HTTPException을 raise하지 않고 로그만 남김 (서버는 계속 실행)
            logger.warning("⚠️ Kafka Consumer가 시작되지 않았습니다. 메시지 처리가 불가능합니다.")
            logger.warning("⚠️ 서버는 계속 실행되지만, Kafka 메시지를 받을 수 없습니다.")
            # 백그라운드에서 재시도하지 않음 (수동 재시작 필요)
    
    async def _process_messages(self):
        """
        메시지 처리 루프
        
        Kafka로부터 메시지를 수신하고 처리합니다.
        """
        try:
            logger.info("🔄 메시지 처리 루프 시작")
            poll_count = 0
            self._consecutive_errors = 0  # 루프 시작 시 연속 오류 카운트 초기화
            while self.running:
                try:
                    # 메시지 폴링 (5초 타임아웃)
                    message_batch = self.consumer.poll(timeout_ms=5000)
                    poll_count += 1
                    
                    # 할당된 파티션 확인
                    assigned = self.consumer.assignment()
                    
                    # 10번마다 상태 로그 출력 (더 자주 로그 출력)
                    if poll_count % 10 == 0:
                        if assigned:
                            offset_info = []
                            for tp in assigned:
                                try:
                                    pos = self.consumer.position(tp)
                                    end_offsets = self.consumer.end_offsets([tp])
                                    end_pos = end_offsets.get(tp, -1)
                                    offset_info.append(f"{tp.topic}[{tp.partition}]: pos={pos}, end={end_pos}")
                                except Exception as e:
                                    offset_info.append(f"{tp.topic}[{tp.partition}]: N/A (error: {e})")
                            logger.info(f"🔄 폴링 중... (poll_count={poll_count}, 파티션 할당됨: {len(assigned)}개, offsets={offset_info})")
                        else:
                            logger.info(f"🔄 폴링 중... (poll_count={poll_count}, 파티션 미할당 - 메시지가 오면 자동 할당됨)")
                    
                    if message_batch:
                        logger.info(f"✅ [instance_id={self.instance_id}] 메시지 배치 수신: {len(message_batch)}개 파티션")
                        # 처리한 offset을 추적하여 중복 처리 방지
                        processed_offsets = set()
                        total_messages = 0
                        for topic_partition, messages in message_batch.items():
                            total_messages += len(messages)
                            logger.info(f"📦 [instance_id={self.instance_id}] 파티션 {topic_partition.topic}[{topic_partition.partition}]에서 {len(messages)}개 메시지 수신")
                            
                            # 시스템 메시지 확인을 위한 로그 추가
                            if topic_partition.topic == KAFKA_TOPIC_CHAT:
                                for msg in messages[:3]:  # 처음 3개만 샘플로 확인
                                    try:
                                        msg_data = msg.value
                                        if isinstance(msg_data, dict):
                                            metadata = msg_data.get("metadata", {})
                                            msg_type = metadata.get("message_type") or msg_data.get("message_type")
                                            if msg_type == "SYSTEM":
                                                logger.info(f"💬 [시스템 메시지 수신 확인] partition={topic_partition.partition}, offset={msg.offset}, message_type={msg_type}, content={msg_data.get('content', '')[:50]}...")
                                    except Exception as e:
                                        logger.debug(f"⚠️ 메시지 샘플 확인 실패: {e}")
                            # canvas-events 토픽인 경우 이벤트 타입도 로그
                            if topic_partition.topic == KAFKA_TOPIC_CANVAS:
                                for msg in messages:
                                    try:
                                        msg_data = msg.value
                                        event_type = msg_data.get('event_type') if msg_data else None
                                        logger.info(f"🎨 canvas-events 메시지: event_type={event_type}, partition={topic_partition.partition}, offset={msg.offset}")
                                    except:
                                        pass
                            for idx, message in enumerate(messages):
                                # 중복 처리 방지: 같은 offset을 이미 처리했는지 확인
                                message_key = (topic_partition.topic, topic_partition.partition, message.offset)
                                if message_key in processed_offsets:
                                    logger.warning(f"⚠️ [instance_id={self.instance_id}] [배치 내 중복] topic={topic_partition.topic}, partition={topic_partition.partition}, offset={message.offset} (건너뜀)")
                                    continue
                                
                                processed_offsets.add(message_key)
                                logger.info(f"📨 [instance_id={self.instance_id}] [배치 처리 {idx+1}/{len(messages)}] topic={topic_partition.topic}, partition={topic_partition.partition}, offset={message.offset}")
                                await self._handle_message(topic_partition.topic, message)
                                logger.info(f"✅ [instance_id={self.instance_id}] [배치 처리 완료 {idx+1}/{len(messages)}] topic={topic_partition.topic}, offset={message.offset}")
                        
                        logger.info(f"✅ [instance_id={self.instance_id}] 총 {total_messages}개 메시지 처리 완료 (중복 제외: {total_messages - len(processed_offsets)}개)")
                        # 메시지 처리 성공 시 연속 오류 카운트 초기화
                        self._consecutive_errors = 0
                    else:
                        # 메시지가 없을 때는 로그를 최소화 (10번마다만 출력)
                        if poll_count % 10 == 0:  # 1초마다 (0.1초 * 10)
                            assigned = self.consumer.assignment()
                            if assigned:
                                logger.debug(f"🔄 메시지 대기 중... (poll_count={poll_count}, 파티션 할당됨: {len(assigned)}개)")
                            else:
                                logger.debug(f"🔄 메시지 대기 중... (poll_count={poll_count}, 파티션 미할당)")
                    
                    # 짧은 대기 (CPU 사용률 조절)
                    await asyncio.sleep(0.1)
                    
                except Exception as e:
                    logger.error(f"❌ 메시지 폴링 중 오류: {e}")
                    self.stats["errors"] += 1
                    self._consecutive_errors += 1
                    # 연속 오류가 10번 발생하면 루프 종료
                    if self._consecutive_errors >= 10:
                        logger.error(f"❌ 연속 오류가 {self._consecutive_errors}번 발생하여 메시지 처리 루프를 종료합니다.")
                        self.running = False
                        break
                    await asyncio.sleep(1)  # 오류 후 1초 대기
                    
        except Exception as e:
            logger.error(f"❌ 메시지 처리 루프 오류: {e}")
            self.stats["errors"] += 1
            import traceback
            logger.error(traceback.format_exc())
        finally:
            self.running = False
            logger.info("🛑 메시지 처리 루프 종료")
    
    async def _handle_message(self, topic: str, message):
        """
        개별 메시지 처리
        
        Args:
            topic: 토픽 이름
            message: 메시지 객체
        """
        try:
            data = message.value
            
            if not data:
                logger.warning(f"⚠️ 빈 메시지 수신: topic={topic}")
                return
            
            timestamp = datetime.now()
            
            # 고유한 메시지 식별자 생성 (중복 호출 추적용)
            message_id = f"{topic}:{message.partition}:{message.offset}"
            logger.info(f"📨 [_handle_message 시작] message_id={message_id}, topic={topic}, partition={message.partition}, offset={message.offset}")
            logger.info(f"📨 메시지 내용: {data}")
            if topic == KAFKA_TOPIC_CHAT and isinstance(data, dict):
                logger.info(f"📨 [수신 메시지 상세] 전체 구조: {json.dumps(data, ensure_ascii=False, indent=2, default=str)}")
                metadata = data.get("metadata", {})
                logger.info(f"📨 [수신 메시지 상세] metadata: {json.dumps(metadata, ensure_ascii=False, indent=2, default=str)}")
                logger.info(f"📨 [수신 메시지 상세] metadata.isSchedule: {metadata.get('isSchedule', 'NOT_FOUND')}, type={type(metadata.get('isSchedule'))}")
            logger.debug(f"📨 메시지 키: {message.key}, 메시지 타임스탬프: {message.timestamp}")
            
            # ⚠️ 메시지 타입별 조기 필터링 (KAFKA_TOPIC_CHAT인 경우)
            if topic == KAFKA_TOPIC_CHAT:
                metadata = (data or {}).get("metadata") or {}
                message_type = metadata.get("message_type") or data.get("message_type") or "TEXT"
                
                # IMAGE 메시지는 chat-producer에서 직접 저장하므로 무시
                if message_type == "IMAGE":
                    logger.warning(f"🚫 이미지 메시지 조기 차단 (Kafka 수신 레벨): topic={topic}, message_type={message_type}")
                    logger.warning(f"🚫 이 메시지는 _handle_chat_message로 전달되지 않습니다. chat-producer에서 이미 직접 저장되었습니다.")
                    logger.warning(f"🚫 메시지 내용: {str(data)[:200]}...")
                    # 통계는 업데이트하지 않고 바로 리턴
                    return
                
                # TEXT 메시지는 chat-consumer에서 처리
                # if message_type == "TEXT":
                #     logger.info(f"📝 텍스트 메시지 처리: topic={topic}, message_type={message_type}")
                #     # TEXT 메시지 처리 로직은 _handle_chat_message에서 처리
            
            # 토픽별 메시지 처리
            if topic == KAFKA_TOPIC_CHAT:
                logger.info(f"✅ chat-messages 토픽으로 라우팅: message_id={message_id}")
                logger.info(f"🔄 [_handle_chat_message 호출 전] message_id={message_id}")
                await self._handle_chat_message(data)
                logger.info(f"✅ [_handle_chat_message 호출 완료] message_id={message_id}")
                self.stats["chat_messages"] += 1
            elif topic == KAFKA_TOPIC_USER_EVENTS:
                logger.info(f"✅ user-events 토픽으로 라우팅")
                logger.info(f"📨 [user-events] 수신 데이터: {data}")
                logger.info(f"📨 [user-events] 데이터 타입: {type(data)}")
                if isinstance(data, dict):
                    logger.info(f"📨 [user-events] event_type={data.get('event_type')}, event={data.get('event')}, user_id={data.get('user_id')}")
                await self._handle_user_event(data)
                self.stats["user_events"] += 1
            elif topic == KAFKA_TOPIC_USER_EVENTS_TOPIC:
                logger.info(f"✅ user-events-topic 토픽으로 라우팅 (회원 탈퇴 전용)")
                logger.info(f"📨 [user-events-topic] 수신 데이터: {data}")
                logger.info(f"📨 [user-events-topic] 데이터 타입: {type(data)}")
                if isinstance(data, dict):
                    logger.info(f"📨 [user-events-topic] event={data.get('event')}, event_type={data.get('event_type')}, user_id={data.get('user_id')}")
                # user-events-topic은 회원 탈퇴 전용 토픽이므로 바로 _handle_user_deleted 호출
                if message.get("event") == "user_deleted":
                    await self._handle_user_deleted(data)
                self.stats["user_events"] += 1
            elif topic == KAFKA_TOPIC_CANVAS:
                logger.info(f"✅ canvas-events 토픽으로 라우팅: message_id={message_id}")
                event_type = data.get('event_type')
                canvas_id = data.get('canvas_id')
                logger.info(f"🎨 캔버스 이벤트 수신: event_type={event_type}, canvas_id={canvas_id}, message_id={message_id}")
                logger.info(f"🎨 전체 이벤트 데이터: {data}")
                await self._handle_canvas_event(data)
                self.stats["canvas_events"] = self.stats.get("canvas_events", 0) + 1
                logger.info(f"✅ canvas-events 이벤트 처리 완료: event_type={event_type}, message_id={message_id}")
            else:
                logger.warning(f"⚠️ 알 수 없는 토픽: {topic}")
            
            # 통계 업데이트
            self.stats["total_processed"] += 1
            self.stats["last_processed"] = timestamp.isoformat()
            
            logger.info(f"✅ [_handle_message 완료] message_id={message_id}, topic={topic}")
            
        except Exception as e:
            logger.error(f"❌ [_handle_message 실패] message_id={message_id}, error={e}")
            self.stats["errors"] += 1
            import traceback
            logger.error(traceback.format_exc())
    
    async def _handle_chat_message(self, data: Dict[str, Any]):
        """
        채팅 메시지 처리 (새로운 구조)
        
        플로우:
        1. Message 저장 (canvas_id는 None으로 시작)
        2. 이미지인 경우: MediaFile, CanvasRoom, CanvasLayer 생성
        3. Message의 canvas_id 업데이트
        4. Reply topic으로 완료 이벤트 발행
        
        Args:
            data: 메시지 데이터 (이미지인 경우 media_id, file_url 포함)
        """
        try:
            user_id = data.get("user_id")
            project_id = data.get("room_id") or data.get("project_id")
            content = data.get("content", "").strip()
            # 고유한 처리 ID 생성 (중복 호출 추적용)
            import uuid
            process_id = str(uuid.uuid4())[:8]
            logger.info(f"📨 [_handle_chat_message 시작] process_id={process_id}, user_id={user_id}, project_id={project_id}, content={content[:30]}...")
            
            metadata = (data or {}).get("metadata") or {}
            message_type = metadata.get("message_type") or data.get("message_type") or "TEXT"
            
            logger.info(f"🔍 [process_id={process_id}] 메시지 타입 확인: message_type={message_type}, metadata={metadata}")
            logger.info(f"🔍 [process_id={process_id}] ⭐ isSchedule 확인: isSchedule={metadata.get('isSchedule', 'NOT_FOUND')}, type={type(metadata.get('isSchedule'))}, bool={bool(metadata.get('isSchedule', False))}")
            logger.info(f"🔍 [process_id={process_id}] ⭐ metadata 전체 키: {list(metadata.keys())}")
            logger.info(f"🔍 [process_id={process_id}] ⭐ metadata 전체 값: {json.dumps(metadata, ensure_ascii=False, indent=2, default=str)}")
            
            # ⚠️ 메시지 타입별 처리 경로:
            # - TEXT: chat-producer에서 브로드캐스트 + Redis 저장 → Kafka 전송 → chat-consumer에서 MySQL 저장
            # - IMAGE: chat-producer에서 직접 MySQL 저장 (Kafka를 거치지 않음)
            # - SYSTEM: chat-producer에서 직접 MySQL 저장 + Kafka 전송 → chat-consumer에서도 저장 (중복 체크로 방지)
            if message_type == "IMAGE":
                logger.warning(f"🚫 이미지 메시지 무시 (chat-producer에서 이미 처리됨): message_type={message_type}, content={data.get('content', '')[:50]}...")
                logger.warning(f"🚫 이 메시지는 저장되지 않습니다. chat-producer에서 이미 직접 저장되었습니다.")
                return  # Message도 저장하지 않고 완전히 무시
            
            # TEXT와 SYSTEM 메시지는 chat-consumer에서 처리
            # ⚠️ 주의: TEXT와 SYSTEM 메시지는 Kafka를 통해 전송되므로 여기서 처리합니다.
            # SYSTEM 메시지는 chat-producer에서도 저장하지만, 중복 체크로 방지됩니다.
            if message_type == "TEXT" or message_type == "SYSTEM":
                if message_type == "SYSTEM":
                    logger.info(f"💬 [process_id={process_id}] 시스템 메시지 처리 시작: message_type={message_type}, content={content[:50]}...")
                else:
                    logger.info(f"📝 [process_id={process_id}] {message_type} 메시지 처리 시작: message_type={message_type}")
                # TEXT와 SYSTEM 메시지는 _save_message_to_mysql에서 처리
            
            # 중복 메시지 체크 (같은 user_id, project_id, content 조합 - timestamp 제외)
            # user_id, project_id, content는 위에서 이미 추출됨
            # ⚠️ 중요: 여러 consumer 인스턴스가 실행되면 인스턴스별로 독립적으로 체크되므로
            #          DB 레벨 중복 체크가 더 중요합니다. 여기서는 추가 안전장치로만 사용합니다.
            
            if user_id and project_id and content:
                # timestamp를 제외하고 user_id, project_id, content만으로 중복 체크
                # (timestamp는 매번 다를 수 있으므로 제외)
                message_key = (str(user_id), str(project_id), content)
                
                # 3초 내에 같은 메시지가 처리되었는지 확인
                from datetime import datetime
                now = datetime.now()
                
                # 즉시 기록 (경쟁 조건 방지) - DB 저장 전에 먼저 체크
                if message_key in self._processed_message_keys:
                    last_processed_time = self._processed_message_keys[message_key]
                    time_diff = (now - last_processed_time).total_seconds()
                    
                    if time_diff < 10.0:  # 10초 내에 같은 메시지가 처리되었으면 무시 (DB 체크 시간과 동일)
                        logger.warning(f"⚠️ [process_id={process_id}] 인스턴스 레벨 중복 메시지 처리 방지: user_id={user_id}, project_id={project_id}, content={content[:30]}..., {time_diff:.2f}초 전에 처리됨")
                        return
                
                # 처리 시간 기록 (체크 전에 기록하여 경쟁 조건 방지)
                # ⚠️ DB 저장 전에 먼저 기록하여 동시 요청 시 경쟁 조건 방지
                self._processed_message_keys[message_key] = now
                logger.info(f"🔒 [process_id={process_id}] 메시지 키 기록: message_key={message_key}, timestamp={now}")
                
                # 15초 후 자동으로 제거 (메모리 정리) - DB 체크 시간보다 길게
                import asyncio
                async def cleanup():
                    await asyncio.sleep(15)
                    if message_key in self._processed_message_keys:
                        del self._processed_message_keys[message_key]
                        logger.debug(f"🧹 메시지 키 정리: message_key={message_key}")
                asyncio.create_task(cleanup())
            
            # 텍스트 메시지만 처리
            # 1. MySQL에 메시지 저장
            logger.info(f"💾 [process_id={process_id}] _save_message_to_mysql 호출 전")
            message_id = await self._save_message_to_mysql(data)
            logger.info(f"💾 [process_id={process_id}] _save_message_to_mysql 호출 완료: message_id={message_id}")
            
            if not message_id:
                logger.warning(f"⚠️ [process_id={process_id}] 메시지 저장 실패 - 처리 중단")
                return
            
            # 2. Reply topic으로 완료 이벤트 발행
            logger.info(f"📤 [process_id={process_id}] _publish_chat_reply 호출 전")
            await self._publish_chat_reply(
                project_id=data.get("room_id") or data.get("project_id"),
                user_id=data.get("user_id"),
                message_id=message_id,
                canvas_id=None,
                file_url=None
            )
            logger.info(f"📤 [process_id={process_id}] _publish_chat_reply 호출 완료")
            
            self.stats["chat_messages"] += 1
            logger.info(f"✅ [_handle_chat_message 완료] process_id={process_id}, message_id={message_id}")
            
        except Exception as e:
            logger.error(f"❌ [_handle_chat_message 실패] process_id={process_id if 'process_id' in locals() else 'unknown'}, error={e}")
            self.stats["errors"] += 1
            import traceback
            logger.error(traceback.format_exc())
    
    async def _save_message_to_mysql(self, data: Dict[str, Any]):
        """
        채팅 메시지를 MySQL에 저장
        
        Args:
            data: 메시지 데이터
        """
        try:
            import uuid
            save_id = str(uuid.uuid4())[:8]
            
            user_id = data.get("user_id")
            project_id = data.get("room_id") or data.get("project_id")
            content = data.get("content")
            metadata = (data or {}).get("metadata") or {}
            
            logger.info(f"💾 [save_id={save_id}] ⭐ _save_message_to_mysql 시작 - metadata: {json.dumps(metadata, ensure_ascii=False, indent=2, default=str)}")
            logger.info(f"💾 [save_id={save_id}] ⭐ _save_message_to_mysql 시작 - metadata.isSchedule: raw={metadata.get('isSchedule', 'NOT_FOUND')}, type={type(metadata.get('isSchedule'))}, bool={bool(metadata.get('isSchedule', False))}")
            
            if not all([user_id, project_id, content]):
                logger.warning(f"⚠️ 필수 데이터가 누락되었습니다: {data}")
                return None
            
            logger.info(f"💾 [DB 저장 시작] save_id={save_id}, user_id={user_id}, project_id={project_id}, content={content[:30]}...")
            
            async with AsyncSessionLocal() as session:
                try:
                    # ⚡ 최적화: message_id로 먼저 중복 체크 (캔버스 이벤트와 동일한 방식)
                    # message_id는 Redis에서 생성된 고유 ID로, 여러 consumer 인스턴스 간 중복 방지에 효과적
                    message_id = metadata.get("message_id")
                    if message_id:
                        from sqlalchemy import select
                        # MessageModel은 파일 상단에서 이미 import됨 (Message as MessageModel)
                        
                        # message_id로 중복 체크 (가장 빠르고 확실한 방법)
                        try:
                            id_check = select(MessageModel).where(
                                MessageModel.message_id == int(message_id)
                            )
                            id_result = await session.execute(id_check)
                            existing_by_id = id_result.scalar_one_or_none()
                            if existing_by_id:
                                logger.debug(f"⏭️ [save_id={save_id}] message_id로 중복 메시지 감지: message_id={message_id} (건너뜀)")
                                return existing_by_id.message_id
                        except Exception as id_check_error:
                            logger.debug(f"⚠️ [save_id={save_id}] message_id 체크 실패 (계속 진행): {id_check_error}")
                    
                    # message_id가 없거나 체크 실패 시 기존 방식 사용 (하위 호환성)
                    # DB 레벨 중복 체크: 최근 10초 내에 같은 메시지가 저장되었는지 확인
                    from sqlalchemy import select, and_, func
                    from datetime import datetime, timedelta
                    
                    check_time = datetime.now() - timedelta(seconds=10)
                    logger.info(f"💾 [save_id={save_id}] 중복 체크 시작: check_time={check_time}")
                    
                    # 동시성 제어를 위해 FOR UPDATE 락 사용 (같은 project_id, sender_id, content 조합에 대해)
                    # ⚠️ 중요: 여러 consumer 인스턴스가 동시에 같은 메시지를 처리할 수 있으므로
                    #          FOR UPDATE 락으로 동시 접근을 제어합니다.
                    duplicate_check = select(MessageModel).where(
                        and_(
                            MessageModel.project_id == int(project_id),
                            MessageModel.sender_id == int(user_id),
                            MessageModel.content == content,
                            MessageModel.message_type == (metadata.get("message_type") or "TEXT"),
                            MessageModel.created_at >= check_time
                        )
                    ).with_for_update(nowait=False).limit(1)  # nowait=False로 변경하여 락 대기
                    
                    try:
                        result = await session.execute(duplicate_check)
                        existing_message = result.scalar_one_or_none()
                    except Exception as lock_error:
                        # 락 획득 실패 시 잠시 대기 후 재시도 (최대 3번)
                        logger.warning(f"⚠️ [save_id={save_id}] 락 획득 실패, 재시도: {lock_error}")
                        import asyncio
                        for retry in range(3):
                            await asyncio.sleep(0.2 * (retry + 1))  # 점진적 대기
                            try:
                                result = await session.execute(duplicate_check)
                                existing_message = result.scalar_one_or_none()
                                break
                            except Exception as retry_error:
                                if retry == 2:  # 마지막 재시도
                                    logger.error(f"❌ [save_id={save_id}] 락 획득 최종 실패: {retry_error}")
                                    raise
                                continue
                    
                    if existing_message:
                        logger.warning(f"⚠️ [save_id={save_id}] DB 레벨 중복 메시지 감지: project_id={project_id}, sender_id={user_id}, content={content[:30]}..., message_id={existing_message.message_id} (건너뜀)")
                        return existing_message.message_id
                     
                    logger.info(f"💾 [save_id={save_id}] 중복 없음, 메시지 생성 시작")
                    
                    # MessageModel 생성 (messages 테이블)
                    # message_id는 Redis에서 생성된 ID를 사용 (AUTO_INCREMENT 대신)
                    is_schedule_raw = metadata.get("isSchedule", False)  # AI 모델로 판단한 일정 메시지 여부
                    is_schedule = bool(is_schedule_raw)
                    message_type_str = metadata.get("message_type") or "TEXT"
                    
                    # 시스템 메시지인 경우 별도 로그
                    if message_type_str == "SYSTEM":
                        logger.info(f"💬 [save_id={save_id}] 시스템 메시지 저장 시작: project_id={project_id}, content={content[:50]}..., sender_id={user_id}")
                    
                    logger.info(f"💾 [save_id={save_id}] ⭐ isSchedule 추출: raw={is_schedule_raw}, type={type(is_schedule_raw)}, converted={is_schedule}, bool(is_schedule)={bool(is_schedule)}")
                    message = MessageModel(
                        message_id=int(message_id) if message_id else None,  # Redis에서 생성된 ID 사용
                        project_id=int(project_id),
                        sender_id=int(user_id),
                        content=content,
                        message_type=message_type_str,
                        canvas_id=None,  # 이미지인 경우 나중에 업데이트
                        is_deleted=False,
                        is_updated=False,
                        is_schedule=is_schedule  # AI 모델로 판단한 일정 메시지 여부
                    )
                    logger.info(f"💾 [save_id={save_id}] ⭐ MessageModel 생성 완료: message.is_schedule={message.is_schedule}, type={type(message.is_schedule)}")
                    
                    logger.info(f"💾 [save_id={save_id}] MessageModel 객체 생성 완료: message_id={message.message_id}, is_schedule={message.is_schedule}, session.add 호출 전")
                    # DB에 저장
                    session.add(message)
                    logger.info(f"💾 [save_id={save_id}] session.add 완료 (is_schedule={message.is_schedule}), flush 호출 전")
                    
                    await session.flush()  # flush로 ID 확인 (AUTO_INCREMENT가 아닌 경우 이미 설정됨)
                    logger.info(f"💾 [save_id={save_id}] flush 완료: message_id={message.message_id}, is_schedule={message.is_schedule}")
                    
                    logger.info(f"💾 [save_id={save_id}] commit 호출 전 (is_schedule={message.is_schedule})")
                    await session.commit()
                    
                    # 시스템 메시지인 경우 별도 로그
                    if message_type_str == "SYSTEM":
                        logger.info(f"💬 [save_id={save_id}] ✅ 시스템 메시지 MySQL 저장 완료: message_id={message.message_id}, project_id={project_id}, content={content[:50]}...")
                    else:
                        logger.info(f"💾 [save_id={save_id}] ⭐ commit 완료: message_id={message.message_id}, is_schedule={message.is_schedule}")
                    
                    await session.refresh(message)
                    logger.info(f"💾 [save_id={save_id}] ⭐ refresh 완료: message.is_schedule={message.is_schedule}")
                    
                    # DB 저장 확인: 새 세션에서 실제로 저장된 값 확인
                    try:
                        from db.database import AsyncSessionLocal as NewAsyncSessionLocal
                        async with NewAsyncSessionLocal() as verify_session:
                            from sqlalchemy import select
                            verify_query = select(MessageModel).where(MessageModel.message_id == message.message_id)
                            verify_result = await verify_session.execute(verify_query)
                            verified_message = verify_result.scalar_one_or_none()
                            if verified_message:
                                logger.info(f"💾 [save_id={save_id}] ⭐ DB 저장 확인 (새 세션): message_id={verified_message.message_id}, is_schedule={verified_message.is_schedule}, type={type(verified_message.is_schedule)}")
                            else:
                                logger.warning(f"💾 [save_id={save_id}] ⚠️ DB 저장 확인 실패: message_id={message.message_id}를 찾을 수 없음")
                    except Exception as verify_error:
                        logger.warning(f"💾 [save_id={save_id}] ⚠️ DB 저장 확인 중 오류: {verify_error}")
                    
                    logger.info(f"✅ [DB 저장 완료] save_id={save_id}, project_id={project_id}, sender_id={user_id}, message_id={message.message_id}")
                    return message.message_id
                except Exception as e:
                    await session.rollback()
                    logger.error(f"❌ [DB 저장 실패] save_id={save_id if 'save_id' in locals() else 'unknown'}, error={e}")
                    import traceback
                    logger.error(traceback.format_exc())
                    raise
                    
        except Exception as e:
            logger.error(f"❌ [MySQL 메시지 저장 실패] save_id={save_id if 'save_id' in locals() else 'unknown'}, error={e}")
            import traceback
            logger.error(traceback.format_exc())
            return None
    
    # 소비자에서의 Redis 캐시 업데이트 로직은 제거되었습니다 (프로듀서 전담)
    
    # ⚠️ 이미지 메시지는 chat-producer에서 직접 처리하므로
    # _handle_image_storage와 _update_message_canvas_id 함수는 더 이상 사용하지 않음
    # (코드는 유지하되 호출하지 않음)
    
    async def _publish_chat_reply(
        self,
        project_id: Any,
        user_id: Any,
        message_id: int,
        canvas_id: Optional[int],
        file_url: Optional[str]
    ):
        """
        chat-producer로 완료 이벤트 발행 (Reply topic)
        
        Args:
            project_id: 프로젝트 ID
            user_id: 사용자 ID
            message_id: 메시지 ID
            canvas_id: 캔버스 ID (이미지인 경우)
            file_url: 이미지 URL (이미지인 경우)
        """
        try:
            # Reply topic 설정
            reply_topic = os.getenv('KAFKA_TOPIC_CHAT_REPLY', 'chat-messages-reply')
            
            # Producer 생성 (임시)
            producer = KafkaProducer(
                bootstrap_servers=KAFKA_BROKER_URL,
                value_serializer=lambda v: json.dumps(v, ensure_ascii=False).encode('utf-8'),
                client_id='chat_consumer_reply_producer'
            )
            
            reply_data = {
                "project_id": str(project_id),
                "user_id": str(user_id),
                "message_id": message_id,
                "canvas_id": canvas_id,
                "file_url": file_url,
                "timestamp": datetime.now().isoformat()
            }
            
            future = producer.send(reply_topic, value=reply_data)
            future.get(timeout=10)
            producer.close()
            
            logger.info(f"✅ Reply 이벤트 발행 완료: message_id={message_id}, canvas_id={canvas_id}")
            
        except Exception as e:
            logger.error(f"❌ Reply 이벤트 발행 실패: {e}")
            # Reply 실패해도 메시지 저장은 완료되었으므로 계속 진행
    
    async def _publish_canvas_object_reply(
        self,
        canvas_id: int,
        layer_id: int,
        temp_id: str,
        actual_id: int,
        user_id: int
    ):
        """
        chat-producer로 캔버스 객체 실제 ID 전송 (Reply topic)
        
        Args:
            canvas_id: 캔버스 ID
            layer_id: 레이어 ID
            temp_id: 임시 ID (Redis에 저장된 temp_id)
            actual_id: 실제 canvas_layer_object_id (MySQL 저장 후 생성된 ID)
            user_id: 사용자 ID
        """
        try:
            # Reply topic 설정
            reply_topic = os.getenv('KAFKA_TOPIC_CANVAS_REPLY', 'canvas-events-reply')
            
            # Producer 생성 (임시)
            producer = KafkaProducer(
                bootstrap_servers=KAFKA_BROKER_URL,
                value_serializer=lambda v: json.dumps(v, ensure_ascii=False).encode('utf-8'),
                client_id='chat_consumer_canvas_reply_producer'
            )
            
            reply_data = {
                "event_type": "canvas_object_id_created",
                "canvas_id": canvas_id,
                "layer_id": layer_id,
                "temp_id": temp_id,
                "actual_id": actual_id,  # 실제 canvas_layer_object_id
                "user_id": user_id,
                "timestamp": datetime.now().isoformat()
            }
            
            future = producer.send(reply_topic, value=reply_data)
            future.get(timeout=10)
            producer.close()
            
            logger.info(f"✅ Canvas Reply 이벤트 발행 완료: temp_id={temp_id} → actual_id={actual_id}")
            
        except Exception as e:
            logger.error(f"❌ Canvas Reply 이벤트 발행 실패: {e}")
            # Reply 실패해도 MySQL 저장은 완료되었으므로 계속 진행
    
    async def _handle_canvas_event(self, data: Dict[str, Any]):
        """
        캔버스 이벤트 처리 (MySQL 저장)
        
        플로우:
        1. Kafka에서 canvas_object_created 이벤트 수신
        2. CanvasLayerObject를 MySQL에 저장
        
        Args:
            data: 캔버스 이벤트 데이터 {
                "event_type": "canvas_object_created",
                "canvas_id": int,
                "layer_id": int,
                "user_id": int,
                "project_id": int,
                "data": {
                    "object_type": str,
                    "x": int,
                    "y": int,
                    "points": List[Dict],
                    "fill": str,
                    "stroke": str,
                    "radius": int,
                    "width": int,
                    "height": int,
                    "z_index": int
                },
                "timestamp": str
            }
        """
        try:
            logger.info(f"🎨 캔버스 이벤트 처리 시작: event_type={data.get('event_type')}, canvas_id={data.get('canvas_id')}")
            logger.debug(f"🎨 전체 데이터: {data}")
            
            event_type = data.get("event_type")
            
            if event_type == "canvas_object_created":
                logger.info(f"📝 canvas_object_created 이벤트 처리 시작")
                await self._handle_canvas_object_created(data)
                logger.info(f"✅ canvas_object_created 이벤트 처리 완료")
            elif event_type == "canvas_object_deleted":
                logger.info(f"🗑️ canvas_object_deleted 이벤트 처리 시작")
                await self._handle_canvas_object_deleted(data)
                logger.info(f"✅ canvas_object_deleted 이벤트 처리 완료")
            elif event_type == "canvas_object_moved":
                logger.info(f"📍 canvas_object_moved 이벤트 처리 시작")
                await self._handle_canvas_object_moved(data)
                logger.info(f"✅ canvas_object_moved 이벤트 처리 완료")
            elif event_type == "comment_created":
                logger.info(f"💬 comment_created 이벤트 처리 시작")
                await self._handle_comment_created(data)
                logger.info(f"✅ comment_created 이벤트 처리 완료")
            elif event_type == "comment_thread_added":
                logger.info(f"💬 comment_thread_added 이벤트 처리 시작")
                await self._handle_comment_thread_added(data)
                logger.info(f"✅ comment_thread_added 이벤트 처리 완료")
            elif event_type == "comment_deleted":
                logger.info(f"🗑️ comment_deleted 이벤트 처리 시작")
                await self._handle_comment_deleted(data)
                logger.info(f"✅ comment_deleted 이벤트 처리 완료")
            elif event_type == "comment_thread_deleted":
                logger.info(f"🗑️ comment_thread_deleted 이벤트 처리 시작")
                await self._handle_comment_thread_deleted(data)
                logger.info(f"✅ comment_thread_deleted 이벤트 처리 완료")
            elif event_type == "canvas_comment_moved":
                logger.info(f"💬 canvas_comment_moved 이벤트 처리 시작")
                await self._handle_canvas_comment_moved(data)
                logger.info(f"✅ canvas_comment_moved 이벤트 처리 완료")
            elif event_type == "comment_thread_updated":
                logger.info(f"✏️ comment_thread_updated 이벤트 처리 시작")
                await self._handle_comment_thread_updated(data)
                logger.info(f"✅ comment_thread_updated 이벤트 처리 완료")
            else:
                logger.warning(f"⚠️ 지원하지 않는 캔버스 이벤트 타입: {event_type}")
                return
                    
        except Exception as e:
            logger.error(f"❌ 캔버스 이벤트 처리 실패: {e}")
            logger.error(f"❌ 실패한 데이터: {data}")
            import traceback
            logger.error(traceback.format_exc())
            self.stats["errors"] += 1
    
    async def _handle_canvas_object_created(self, data: Dict[str, Any]):
        """
        캔버스 객체 생성 이벤트 처리 (기존 로직)
        """
        logger.info(f"📥 _handle_canvas_object_created 호출: canvas_id={data.get('canvas_id')}")
        
        # 기존 _handle_canvas_event의 로직을 여기로 이동
        canvas_id = data.get("canvas_id")
        object_data = data.get("data", {})
        layer_id = object_data.get("layer_id")
        user_id = object_data.get("user_id")
        
        logger.info(f"🔍 데이터 파싱: canvas_id={canvas_id}, layer_id={layer_id}, user_id={user_id}")
        logger.debug(f"🔍 object_data: {object_data}")
        
        try:
            canvas_id = int(canvas_id) if canvas_id else None
        except (ValueError, TypeError):
            canvas_id = None
        
        if not all([canvas_id, layer_id, user_id]):
            logger.warning(f"⚠️ 필수 데이터가 누락되었습니다: canvas_id={canvas_id}, layer_id={layer_id}, user_id={user_id}")
            logger.warning(f"⚠️ 전체 data: {data}")
            return
        
        logger.info(f"✅ 필수 데이터 검증 완료: canvas_id={canvas_id}, layer_id={layer_id}, user_id={user_id}")
        
        # Redis에서 생성한 ID를 명시적으로 사용 (auto_increment 우회)
        object_id = object_data.get("canvas_layer_object_id")
        if not object_id:
            logger.warning(f"⚠️ canvas_layer_object_id가 없음: {object_data}, MySQL 저장 건너뜀")
            return
        
        async with AsyncSessionLocal() as session:
            try:
                from models.canvas import CanvasLayerObject
                from sqlalchemy import select
                
                # ⚡ 최적화: ID 충돌 확인을 먼저 수행 (레이어 확인보다 빠름)
                # 이미 처리된 메시지면 바로 스킵 (DB 조회 1회만)
                try:
                    existing_check = select(CanvasLayerObject).where(
                        CanvasLayerObject.canvas_layer_object_id == int(object_id)
                    )
                    existing_result = await session.execute(existing_check)
                    existing_obj = existing_result.scalar_one_or_none()
                    if existing_obj:
                        # 이미 처리된 메시지 (과거 메시지 또는 중복 요청)
                        # DEBUG 레벨로 낮춰서 불필요한 로그 방지
                        logger.debug(f"⏭️ 이미 처리된 메시지 스킵: object_id={object_id}")
                        return
                except Exception as check_error:
                    logger.debug(f"⚠️ 기존 객체 확인 실패 (계속 진행): {check_error}")
                
                # ID 충돌이 없으면 레이어 존재 여부 확인 (Foreign key 제약 조건 확인)
                logger.info(f"🔍 MySQL 저장 시도: canvas_id={canvas_id}, layer_id={layer_id}, object_id={object_id}, object_type={object_data.get('object_type')}")
                
                try:
                    from models.canvas import CanvasLayer
                    
                    layer_check = select(CanvasLayer).where(
                        CanvasLayer.canvas_layer_id == int(layer_id)
                    )
                    layer_result = await session.execute(layer_check)
                    layer = layer_result.scalar_one_or_none()
                    
                    if not layer:
                        # 레이어가 없는 경우는 Producer에서 이미 차단되어야 하지만, 과거 메시지가 있을 수 있음
                        logger.debug(f"⚠️ 레이어가 존재하지 않음 (과거 메시지 가능성): layer_id={layer_id}, canvas_id={canvas_id}")
                        return
                    
                    logger.debug(f"✅ 레이어 존재 확인: layer_id={layer_id}, user_id={layer.user_id}, canvas_id={layer.canvas_id}")
                except Exception as layer_check_error:
                    logger.error(f"❌ 레이어 확인 실패: {layer_check_error}")
                    return
                
                # PEN 타입인 경우 x, y를 points[0]으로 설정 (처음 그릴 때 x, y가 null인 경우 방지)
                x_value = object_data.get("x")
                y_value = object_data.get("y")
                points_value = object_data.get("points")
                
                if object_data.get("object_type") == "PEN" and points_value:
                    if not x_value and not y_value:
                        # points 배열에서 첫 번째 점의 좌표를 x, y로 설정
                        if isinstance(points_value, str):
                            import json
                            points_value = json.loads(points_value)
                        
                        if points_value and len(points_value) > 0:
                            first_point = points_value[0]
                            if isinstance(first_point, dict):
                                x_value = first_point.get('x')
                                y_value = first_point.get('y')
                            else:
                                x_value = getattr(first_point, 'x', None)
                                y_value = getattr(first_point, 'y', None)
                            
                            logger.info(f"📍 PEN 타입 객체 x, y 자동 설정: x={x_value}, y={y_value}, points_count={len(points_value)}")
                
                canvas_object = CanvasLayerObject(
                    canvas_layer_object_id=int(object_id),  # Redis에서 생성한 ID 명시적 지정
                    canvas_layer_id=int(layer_id),
                    object_type=object_data.get("object_type", "PEN"),
                    x=x_value,
                    y=y_value,
                    points=points_value,
                    fill=object_data.get("fill"),
                    stroke=object_data.get("stroke"),
                    radius=object_data.get("radius"),
                    width=object_data.get("width"),
                    height=object_data.get("height"),
                    z_index=object_data.get("z_index", 0)
                )
                
                logger.debug(f"🔍 생성된 객체: canvas_layer_object_id={canvas_object.canvas_layer_object_id}, canvas_layer_id={canvas_object.canvas_layer_id}")
                logger.debug(f"🔍 모델 속성: autoincrement={CanvasLayerObject.__table__.columns['canvas_layer_object_id'].autoincrement}")
                
                session.add(canvas_object)
                logger.debug(f"🔍 session.add 완료, flush 시도...")
                await session.flush()  # DB에 반영 (아직 commit 아님)
                logger.debug(f"🔍 flush 완료!")
                
                # flush 후 실제로 DB에 반영되었는지 확인 (같은 트랜잭션 내에서)
                try:
                    verify_query = select(CanvasLayerObject).where(
                        CanvasLayerObject.canvas_layer_object_id == int(object_id)
                    )
                    verify_result = await session.execute(verify_query)
                    saved_obj = verify_result.scalar_one_or_none()
                    
                    if not saved_obj:
                        logger.error(f"❌ 캔버스 객체 flush 실패: flush 후에도 조회되지 않음! object_id={object_id}")
                        raise Exception(f"Flush 후 데이터 조회 실패: object_id={object_id}")
                    
                    logger.debug(f"🔍 flush 검증 완료: object_id={object_id}")
                except Exception as verify_error:
                    logger.error(f"❌ flush 검증 실패: {verify_error}")
                    await session.rollback()
                    raise
                
                # 이제 commit 시도
                logger.debug(f"🔍 commit 시도...")
                await session.commit()
                logger.debug(f"🔍 commit 완료!")
                
                # commit 후 새 세션에서 실제 저장 확인
                try:
                    async with AsyncSessionLocal() as verify_session:
                        verify_query = select(CanvasLayerObject).where(
                            CanvasLayerObject.canvas_layer_object_id == int(object_id)
                        )
                        verify_result = await verify_session.execute(verify_query)
                        saved_obj = verify_result.scalar_one_or_none()
                        
                        if saved_obj:
                            logger.info(f"✅ 캔버스 객체 MySQL 저장 완료 (검증됨): canvas_id={canvas_id}, layer_id={layer_id}, object_id={object_id}, user_id={user_id}")
                        else:
                            logger.error(f"❌ 캔버스 객체 MySQL 저장 실패: commit 후에도 새 세션에서 조회되지 않음! object_id={object_id}")
                            logger.error(f"❌ 저장 시도한 데이터: canvas_id={canvas_id}, layer_id={layer_id}, object_id={object_id}")
                            raise Exception(f"Commit 후 새 세션에서 데이터 조회 실패: object_id={object_id}")
                except Exception as verify_error:
                    logger.error(f"❌ 저장 검증 실패: {verify_error}")
                    raise
                
                # reply topic 전송 불필요 (ID는 이미 확정되어 있고 브로드캐스트됨)
                
            except Exception as e:
                await session.rollback()
                error_msg = str(e)
                logger.error(f"❌ 캔버스 객체 MySQL 저장 실패: {error_msg}")
                logger.error(f"❌ 저장 시도한 데이터: canvas_id={canvas_id}, layer_id={layer_id}, object_id={object_id}")
                
                # Foreign key 제약 조건 위반 에러 확인
                if "foreign key constraint fails" in error_msg.lower() or "1452" in error_msg:
                    logger.error(f"❌ Foreign key 제약 조건 위반: layer_id={layer_id}가 canvas_layers 테이블에 존재하지 않습니다.")
                    logger.error(f"❌ 해결 방법: 프론트엔드에서 유효한 layer_id를 전송해야 합니다.")
                    logger.error(f"❌ 저장을 건너뜁니다. (무한 반복 방지)")
                    return  # 에러를 raise하지 않고 건너뜀
                
                # AUTO_INCREMENT 관련 에러인지 확인
                if "auto_increment" in error_msg.lower() or "duplicate" in error_msg.lower():
                    logger.error(f"❌ AUTO_INCREMENT 또는 ID 충돌 문제 가능성!")
                    logger.error(f"❌ 해결 방법: ALTER TABLE canvas_layer_objects MODIFY COLUMN canvas_layer_object_id BIGINT NOT NULL;")
                
                import traceback
                logger.error(traceback.format_exc())
                
                # 기타 에러는 로그만 남기고 건너뜀 (consumer가 멈추지 않도록)
                logger.error(f"❌ 예상치 못한 에러 발생. 저장을 건너뜁니다.")
                return
    
    async def _handle_comment_created(self, data: Dict[str, Any]):
        """
        말풍선 생성 이벤트 처리 (MySQL 저장)
        """
        logger.info(f"📥 _handle_comment_created 호출: canvas_id={data.get('canvas_id')}")
        
        canvas_id = data.get("canvas_id")
        comment_data = data.get("data", {})
        layer_id = comment_data.get("layer_id")
        user_id = comment_data.get("user_id")
        
        logger.info(f"🔍 데이터 파싱: canvas_id={canvas_id}, layer_id={layer_id}, user_id={user_id}")
        logger.debug(f"🔍 comment_data: {comment_data}")
        logger.debug(f"🔍 profile_image: {comment_data.get('profile_image')}")
        
        try:
            canvas_id = int(canvas_id) if canvas_id else None
        except (ValueError, TypeError):
            canvas_id = None
        
        if not all([canvas_id, layer_id, user_id]):
            logger.warning(f"⚠️ 필수 데이터가 누락되었습니다: canvas_id={canvas_id}, layer_id={layer_id}, user_id={user_id}")
            logger.warning(f"⚠️ 전체 data: {data}")
            return
        
        logger.info(f"✅ 필수 데이터 검증 완료: canvas_id={canvas_id}, layer_id={layer_id}, user_id={user_id}")
        
        async with AsyncSessionLocal() as session:
            try:
                from models.canvas import CanvasLayerComment
                from sqlalchemy import select
                
                # Redis에서 생성한 ID를 명시적으로 사용
                layer_comment_id = comment_data.get("layer_comment_id")
                if not layer_comment_id:
                    logger.warning(f"⚠️ layer_comment_id가 없음: {comment_data}, MySQL 저장 건너뜀")
                    return
                
                logger.info(f"🔍 MySQL 저장 시도: canvas_id={canvas_id}, layer_id={layer_id}, layer_comment_id={layer_comment_id}")
                
                # 레이어 존재 여부 확인
                try:
                    from models.canvas import CanvasLayer
                    layer_check = select(CanvasLayer).where(
                        CanvasLayer.canvas_layer_id == int(layer_id)
                    )
                    layer_result = await session.execute(layer_check)
                    layer = layer_result.scalar_one_or_none()
                    
                    if not layer:
                        logger.error(f"❌ 레이어가 존재하지 않음: layer_id={layer_id}, canvas_id={canvas_id}")
                        logger.error(f"❌ Foreign key 제약 조건 위반: canvas_layers 테이블에 layer_id={layer_id}가 없습니다.")
                        logger.error(f"❌ 저장을 건너뜁니다. 프론트엔드에서 유효한 layer_id를 전송해야 합니다.")
                        logger.warning(f"⚠️ 이 메시지는 건너뛰지만 offset은 커밋됩니다. (무한 반복 방지)")
                        return
                    
                    logger.debug(f"✅ 레이어 존재 확인: layer_id={layer_id}, user_id={layer.user_id}, canvas_id={layer.canvas_id}")
                except Exception as layer_check_error:
                    logger.error(f"❌ 레이어 확인 실패: {layer_check_error}")
                    logger.error(f"❌ 저장을 건너뜁니다.")
                    return
                
                # 기존 데이터와 ID 충돌 확인 (트랜잭션 내에서)
                try:
                    existing_check = select(CanvasLayerComment).where(
                        CanvasLayerComment.layer_comment_id == int(layer_comment_id)
                    )
                    existing_result = await session.execute(existing_check)
                    existing_comment = existing_result.scalar_one_or_none()
                    if existing_comment:
                        logger.warning(f"⚠️ ID 충돌: layer_comment_id={layer_comment_id}가 이미 존재함!")
                        logger.info(f"⏭️ 기존 말풍선이 있으므로 저장 건너뜀: layer_comment_id={layer_comment_id}")
                        return
                except Exception as check_error:
                    logger.warning(f"⚠️ 기존 말풍선 확인 실패 (무시하고 계속): {check_error}")
                
                # 말풍선 생성 (첫 댓글은 content에 저장되지 않음 - thread로 저장됨)
                profile_image = comment_data.get("profile_image")
                canvas_comment = CanvasLayerComment(
                    layer_comment_id=int(layer_comment_id),  # Redis에서 생성한 ID 명시적 지정
                    canvas_layer_id=int(layer_id),
                    x=comment_data.get("x"),
                    y=comment_data.get("y"),
                    creator_id=comment_data.get("creator_id", user_id),
                    profile_image=profile_image  # 프로필 이미지 저장
                )
                
                logger.info(f"🔍 생성된 말풍선: layer_comment_id={canvas_comment.layer_comment_id}, canvas_layer_id={canvas_comment.canvas_layer_id}, profile_image={profile_image}")
                
                try:
                    session.add(canvas_comment)
                    logger.debug(f"🔍 session.add 완료, flush 시도...")
                    await session.flush()
                except Exception as insert_error:
                    # 중복 키 에러 처리 (이미 다른 consumer가 처리했을 수 있음)
                    error_str = str(insert_error)
                    if "Duplicate entry" in error_str or "1062" in error_str:
                        logger.warning(f"⚠️ 중복 키 에러 발생 (이미 처리된 메시지일 수 있음): layer_comment_id={layer_comment_id}")
                        logger.info(f"⏭️ 중복 키 에러이므로 저장 건너뜀: layer_comment_id={layer_comment_id}")
                        await session.rollback()
                        return
                    else:
                        # 다른 에러는 다시 raise
                        raise
                logger.debug(f"🔍 flush 완료!")
                
                # 첫 댓글을 thread로 저장 (Redis에서 생성한 thread_id 사용)
                if comment_data.get("content"):
                    from models.canvas import CanvasCommentThread
                    thread_id = comment_data.get("thread_id")
                    if not thread_id:
                        logger.warning(f"⚠️ thread_id가 없음: comment_data={comment_data}, 첫 댓글 저장 건너뜀")
                    else:
                        thread_id = int(thread_id)
                        # thread_id 중복 체크
                        existing_thread_check = select(CanvasCommentThread).where(
                            CanvasCommentThread.thread_id == thread_id
                        )
                        existing_thread_result = await session.execute(existing_thread_check)
                        existing_thread = existing_thread_result.scalar_one_or_none()
                        
                        if existing_thread:
                            logger.warning(f"⚠️ thread_id 충돌: thread_id={thread_id}가 이미 존재함! (건너뜀)")
                        else:
                            first_thread = CanvasCommentThread(
                                thread_id=thread_id,  # Redis에서 생성한 thread_id 사용
                                layer_comment_id=int(layer_comment_id),
                                user_id=comment_data.get("creator_id", user_id),
                                content=comment_data.get("content")
                            )
                            session.add(first_thread)
                            logger.debug(f"🔍 첫 댓글 thread 추가 완료: thread_id={thread_id}")
                
                # flush 검증
                try:
                    verify_query = select(CanvasLayerComment).where(
                        CanvasLayerComment.layer_comment_id == int(layer_comment_id)
                    )
                    verify_result = await session.execute(verify_query)
                    saved_comment = verify_result.scalar_one_or_none()
                    
                    if not saved_comment:
                        logger.error(f"❌ 말풍선 flush 실패: flush 후에도 조회되지 않음! layer_comment_id={layer_comment_id}")
                        raise Exception(f"Flush 후 데이터 조회 실패: layer_comment_id={layer_comment_id}")
                    
                    logger.debug(f"🔍 flush 검증 완료: layer_comment_id={layer_comment_id}")
                except Exception as verify_error:
                    logger.error(f"❌ flush 검증 실패: {verify_error}")
                    await session.rollback()
                    raise
                
                # commit
                logger.debug(f"🔍 commit 시도...")
                await session.commit()
                logger.debug(f"🔍 commit 완료!")
                
                # commit 후 새 세션에서 검증
                try:
                    async with AsyncSessionLocal() as verify_session:
                        verify_query = select(CanvasLayerComment).where(
                            CanvasLayerComment.layer_comment_id == int(layer_comment_id)
                        )
                        verify_result = await verify_session.execute(verify_query)
                        saved_comment = verify_result.scalar_one_or_none()
                        
                        if saved_comment:
                            logger.info(f"✅ 말풍선 MySQL 저장 완료 (검증됨): canvas_id={canvas_id}, layer_id={layer_id}, layer_comment_id={layer_comment_id}, user_id={user_id}")
                        else:
                            logger.error(f"❌ 말풍선 MySQL 저장 실패: commit 후에도 새 세션에서 조회되지 않음! layer_comment_id={layer_comment_id}")
                            raise Exception(f"Commit 후 새 세션에서 데이터 조회 실패: layer_comment_id={layer_comment_id}")
                except Exception as verify_error:
                    logger.error(f"❌ 저장 검증 실패: {verify_error}")
                    raise
                
            except Exception as e:
                await session.rollback()
                error_msg = str(e)
                logger.error(f"❌ 말풍선 MySQL 저장 실패: {error_msg}")
                logger.error(f"❌ 저장 시도한 데이터: canvas_id={canvas_id}, layer_id={layer_id}, layer_comment_id={comment_data.get('layer_comment_id')}")
                
                # Foreign key 제약 조건 위반 에러 확인
                if "foreign key constraint fails" in error_msg.lower() or "1452" in error_msg:
                    logger.error(f"❌ Foreign key 제약 조건 위반: layer_id={layer_id}가 canvas_layers 테이블에 존재하지 않습니다.")
                    logger.error(f"❌ 해결 방법: 프론트엔드에서 유효한 layer_id를 전송해야 합니다.")
                    logger.error(f"❌ 저장을 건너뜁니다. (무한 반복 방지)")
                    return
                
                import traceback
                logger.error(traceback.format_exc())
                logger.error(f"❌ 예상치 못한 에러 발생. 저장을 건너뜁니다.")
                return
    
    async def _handle_comment_thread_added(self, data: Dict[str, Any]):
        """
        말풍선 댓글 추가 이벤트 처리 (MySQL 저장)
        """
        message_id = data.get("data", {}).get("_message_id", "unknown")
        logger.info(f"📥 _handle_comment_thread_added 호출: message_id={message_id}")
        
        # message_id 기반 중복 처리 방지
        if message_id != "unknown" and message_id in self._processed_message_ids:
            logger.warning(f"⚠️ 이미 처리된 message_id: {message_id} (건너뜀)")
            return
        
        comment_data = data.get("data", {})
        layer_comment_id = comment_data.get("layer_comment_id")
        user_id = comment_data.get("user_id")
        content = comment_data.get("content")
        profile_image = comment_data.get("profile_image")  # 프로필 이미지 (브로드캐스트용, 현재는 DB에 저장하지 않음)
        
        logger.info(f"🔍 데이터 파싱: message_id={message_id}, layer_comment_id={layer_comment_id}, user_id={user_id}, profile_image={profile_image}")
        
        # message_id 기록 (처리 시작)
        if message_id != "unknown":
            self._processed_message_ids.add(message_id)
            # 10초 후 자동으로 제거 (메모리 정리)
            import asyncio
            async def cleanup_message_id():
                await asyncio.sleep(10)
                if message_id in self._processed_message_ids:
                    self._processed_message_ids.remove(message_id)
                    logger.debug(f"🧹 message_id 정리: {message_id}")
            asyncio.create_task(cleanup_message_id())
        
        if not all([layer_comment_id, user_id, content]):
            logger.warning(f"⚠️ 필수 데이터가 누락되었습니다: layer_comment_id={layer_comment_id}, user_id={user_id}, content={content}")
            return
        
        logger.info(f"✅ 필수 데이터 검증 완료: layer_comment_id={layer_comment_id}, user_id={user_id}, profile_image={profile_image}")
        
        async with AsyncSessionLocal() as session:
            try:
                from models.canvas import CanvasCommentThread, CanvasLayerComment
                from sqlalchemy import select
                
                # 말풍선 존재 확인
                comment_check = select(CanvasLayerComment).where(
                    CanvasLayerComment.layer_comment_id == int(layer_comment_id)
                )
                comment_result = await session.execute(comment_check)
                comment = comment_result.scalar_one_or_none()
                
                if not comment:
                    logger.error(f"❌ 말풍선이 존재하지 않음: layer_comment_id={layer_comment_id}")
                    logger.error(f"❌ Foreign key 제약 조건 위반: canvas_layer_comments 테이블에 layer_comment_id={layer_comment_id}가 없습니다.")
                    logger.error(f"❌ 저장을 건너뜁니다.")
                    return
                
                logger.debug(f"✅ 말풍선 존재 확인: layer_comment_id={layer_comment_id}")
                
                # 중복 체크: message_id 기반 먼저 확인 (가장 빠르고 정확)
                # 그 다음 DB 레벨 중복 체크
                from datetime import datetime, timedelta
                now = datetime.now()
                time_threshold = now - timedelta(seconds=10)  # 10초로 확대 (더 안전하게)
                
                # 최근 10초 내 같은 사용자가 같은 내용을 작성한 댓글 확인
                duplicate_check = select(CanvasCommentThread).where(
                    CanvasCommentThread.layer_comment_id == int(layer_comment_id),
                    CanvasCommentThread.user_id == int(user_id),
                    CanvasCommentThread.content == content,
                    CanvasCommentThread.created_at >= time_threshold
                ).order_by(CanvasCommentThread.created_at.desc())
                
                duplicate_result = await session.execute(duplicate_check)
                duplicate_threads = duplicate_result.scalars().all()
                
                if duplicate_threads:
                    # 최신 댓글이 방금 저장된 것인지 확인 (10초 이내)
                    latest_thread = duplicate_threads[0]
                    # created_at을 naive datetime으로 변환
                    created_at_naive = latest_thread.created_at.replace(tzinfo=None) if latest_thread.created_at.tzinfo else latest_thread.created_at
                    # timedelta 객체 생성 후 total_seconds() 호출
                    time_diff = (now - created_at_naive).total_seconds()
                    
                    logger.info(f"🔍 중복 체크 상세: layer_comment_id={layer_comment_id}, user_id={user_id}, content={content[:30]}..., time_diff={time_diff:.2f}초, latest_thread_id={latest_thread.thread_id}, latest_created_at={latest_thread.created_at}")
                    
                    if time_diff < 10.0:  # 10초 이내에 저장된 댓글이 있으면 중복으로 간주
                        logger.warning(f"⚠️ 중복 댓글 감지: message_id={message_id}, layer_comment_id={layer_comment_id}, user_id={user_id}, content={content[:50]}... (방금 저장된 댓글과 동일, {time_diff:.2f}초 전)")
                        logger.warning(f"⚠️ 기존 댓글 ID: {latest_thread.thread_id}, 생성 시간: {latest_thread.created_at}")
                        logger.warning(f"⚠️ 이 메시지는 건너뛰지만 offset은 커밋됩니다. (무한 반복 방지)")
                        logger.warning(f"⚠️ 중복 댓글 건너뜀: 저장하지 않음 (message_id={message_id})")
                        # message_id 제거 (중복으로 감지되었으므로 처리 목록에서 제거)
                        if message_id != "unknown" and message_id in self._processed_message_ids:
                            self._processed_message_ids.remove(message_id)
                        return
                    else:
                        logger.debug(f"🔍 중복 체크 통과: 최근 댓글이 {time_diff:.2f}초 전에 저장됨 (10초 이상 차이)")
                
                # Kafka 메시지에서 thread_id 가져오기 (Redis에서 생성한 ID)
                thread_id = comment_data.get('thread_id')
                if not thread_id:
                    logger.warning(f"⚠️ thread_id가 없음: comment_data={comment_data}, MySQL 저장 건너뜀")
                    # message_id 제거 (처리 실패)
                    if message_id != "unknown" and message_id in self._processed_message_ids:
                        self._processed_message_ids.remove(message_id)
                    return
                
                thread_id = int(thread_id)
                logger.info(f"🔍 thread_id 확인: thread_id={thread_id}")
                
                # thread_id 중복 체크 (이미 존재하는지 확인)
                existing_thread_check = select(CanvasCommentThread).where(
                    CanvasCommentThread.thread_id == thread_id
                )
                existing_thread_result = await session.execute(existing_thread_check)
                existing_thread = existing_thread_result.scalar_one_or_none()
                
                if existing_thread:
                    logger.warning(f"⚠️ thread_id 충돌: thread_id={thread_id}가 이미 존재함! (건너뜀)")
                    # message_id 제거 (처리 실패)
                    if message_id != "unknown" and message_id in self._processed_message_ids:
                        self._processed_message_ids.remove(message_id)
                    return
                
                # 댓글(thread) 생성 (Redis에서 생성한 thread_id 사용)
                # 참고: 현재 CanvasCommentThread 모델에는 profile_image 필드가 없음
                # 필요하면 나중에 테이블에 추가 가능
                thread = CanvasCommentThread(
                    thread_id=thread_id,  # Redis에서 생성한 thread_id 사용
                    layer_comment_id=int(layer_comment_id),
                    user_id=int(user_id),
                    content=content
                )
                logger.debug(f"🔍 생성된 댓글: layer_comment_id={thread.layer_comment_id}, user_id={thread.user_id}, profile_image={profile_image} (브로드캐스트용)")
                
                # 저장 전 최종 중복 체크 (flush 전에 한 번 더 확인)
                # 같은 트랜잭션 내에서 방금 추가한 객체와 중복 체크
                final_duplicate_check = select(CanvasCommentThread).where(
                    CanvasCommentThread.layer_comment_id == int(layer_comment_id),
                    CanvasCommentThread.user_id == int(user_id),
                    CanvasCommentThread.content == content,
                    CanvasCommentThread.created_at >= time_threshold  # 시간 범위도 포함
                ).order_by(CanvasCommentThread.created_at.desc()).limit(1)
                
                final_duplicate_result = await session.execute(final_duplicate_check)
                final_duplicate = final_duplicate_result.scalar_one_or_none()
                
                if final_duplicate:
                    # 이미 같은 댓글이 존재함 (방금 추가한 것이 아닌 다른 것)
                    created_at_naive = final_duplicate.created_at.replace(tzinfo=None) if final_duplicate.created_at.tzinfo else final_duplicate.created_at
                    time_diff = (now - created_at_naive).total_seconds()
                    
                    if time_diff < 10.0:  # 10초로 확대
                        logger.warning(f"⚠️ 최종 중복 체크 실패: 같은 댓글이 {time_diff:.2f}초 전에 이미 존재함 (thread_id={final_duplicate.thread_id})")
                        await session.rollback()
                        # message_id 제거 (중복으로 감지되었으므로 처리 목록에서 제거)
                        if message_id != "unknown" and message_id in self._processed_message_ids:
                            self._processed_message_ids.remove(message_id)
                        return
                
                logger.info(f"🔍 MySQL 저장 시도 전: layer_comment_id={layer_comment_id}, user_id={user_id}, content={content[:30]}..., thread_id={thread.thread_id if hasattr(thread, 'thread_id') else 'None (아직 생성 안됨)'}")
                
                session.add(thread)
                await session.flush()
                
                logger.info(f"🔍 flush 후: thread_id={thread.thread_id}")
                
                # commit
                await session.commit()
                
                logger.info(f"✅ 말풍선 댓글 MySQL 저장 완료: message_id={message_id}, layer_comment_id={layer_comment_id}, user_id={user_id}, thread_id={thread.thread_id}, content={content[:30]}...")
                
                # 저장 확인: 실제로 DB에 저장되었는지 확인 (새 세션에서)
                from db.database import AsyncSessionLocal as NewAsyncSessionLocal
                async with NewAsyncSessionLocal() as verify_session:
                    verify_query = select(CanvasCommentThread).where(
                        CanvasCommentThread.thread_id == thread.thread_id
                    )
                    verify_result = await verify_session.execute(verify_query)
                    verify_thread = verify_result.scalar_one_or_none()
                    
                    if verify_thread:
                        logger.info(f"✅ 저장 확인 완료: thread_id={thread.thread_id}, content={verify_thread.content[:30]}...")
                    else:
                        logger.error(f"❌ 저장 확인 실패: thread_id={thread.thread_id}가 DB에 없습니다!")
                
            except Exception as e:
                await session.rollback()
                error_msg = str(e)
                logger.error(f"❌ 말풍선 댓글 MySQL 저장 실패: {error_msg}")
                
                import traceback
                logger.error(traceback.format_exc())
                logger.error(f"❌ 예상치 못한 에러 발생. 저장을 건너뜁니다.")
                # message_id 제거 (에러 발생 시 처리 목록에서 제거)
                if message_id != "unknown" and message_id in self._processed_message_ids:
                    self._processed_message_ids.remove(message_id)
                return
    
    async def _handle_comment_deleted(self, data: Dict[str, Any]):
        """
        말풍선 삭제 이벤트 처리 (MySQL 삭제)
        """
        logger.info(f"📥 _handle_comment_deleted 호출")
        
        comment_data = data.get("data", {})
        layer_comment_id = comment_data.get("layer_comment_id")
        
        logger.info(f"🔍 데이터 파싱: layer_comment_id={layer_comment_id}")
        
        if not layer_comment_id:
            logger.warning(f"⚠️ layer_comment_id가 누락되었습니다: {comment_data}")
            return
        
        logger.info(f"✅ 필수 데이터 검증 완료: layer_comment_id={layer_comment_id}")
        
        async with AsyncSessionLocal() as session:
            try:
                from models.canvas import CanvasLayerComment
                from sqlalchemy import delete, select
                
                # 말풍선 존재 확인
                comment_check = select(CanvasLayerComment).where(
                    CanvasLayerComment.layer_comment_id == int(layer_comment_id)
                )
                comment_result = await session.execute(comment_check)
                comment = comment_result.scalar_one_or_none()
                
                if not comment:
                    logger.warning(f"⚠️ 삭제할 말풍선이 존재하지 않음: layer_comment_id={layer_comment_id} (이미 삭제되었거나 없음)")
                    # 이미 삭제되었으면 성공으로 처리
                    await session.commit()
                    return
                
                # 먼저 관련된 댓글(threads) 삭제 (외래키 제약조건 때문에)
                from models.canvas import CanvasCommentThread
                delete_threads_query = delete(CanvasCommentThread).where(
                    CanvasCommentThread.layer_comment_id == int(layer_comment_id)
                )
                await session.execute(delete_threads_query)
                logger.debug(f"🗑️ 관련 댓글 삭제 완료: layer_comment_id={layer_comment_id}")
                
                # 그 다음 말풍선 삭제
                delete_query = delete(CanvasLayerComment).where(
                    CanvasLayerComment.layer_comment_id == int(layer_comment_id)
                )
                await session.execute(delete_query)
                
                await session.commit()
                
                logger.info(f"✅ 말풍선 MySQL 삭제 완료: layer_comment_id={layer_comment_id} (관련 댓글 포함)")
                
            except Exception as e:
                await session.rollback()
                error_msg = str(e)
                logger.error(f"❌ 말풍선 MySQL 삭제 실패: {error_msg}")
                
                import traceback
                logger.error(traceback.format_exc())
                logger.error(f"❌ 예상치 못한 에러 발생. 삭제를 건너뜁니다.")
                return
    
    async def _handle_comment_thread_deleted(self, data: Dict[str, Any]):
        """
        댓글 삭제 이벤트 처리 (MySQL 삭제)
        """
        logger.info(f"📥 _handle_comment_thread_deleted 호출")
        
        comment_data = data.get("data", {})
        layer_comment_id = comment_data.get("layer_comment_id")
        thread_id = comment_data.get("thread_id")
        
        logger.info(f"🔍 데이터 파싱: layer_comment_id={layer_comment_id}, thread_id={thread_id}")
        
        if not all([layer_comment_id, thread_id]):
            logger.warning(f"⚠️ layer_comment_id 또는 thread_id가 누락되었습니다: {comment_data}")
            return
        
        logger.info(f"✅ 필수 데이터 검증 완료: layer_comment_id={layer_comment_id}, thread_id={thread_id}")
        
        async with AsyncSessionLocal() as session:
            try:
                from models.canvas import CanvasCommentThread
                from sqlalchemy import delete, select
                
                # 댓글 존재 확인
                thread_check = select(CanvasCommentThread).where(
                    CanvasCommentThread.thread_id == int(thread_id),
                    CanvasCommentThread.layer_comment_id == int(layer_comment_id)
                )
                thread_result = await session.execute(thread_check)
                thread = thread_result.scalar_one_or_none()
                
                if not thread:
                    logger.warning(f"⚠️ 삭제할 댓글이 존재하지 않음: thread_id={thread_id}, layer_comment_id={layer_comment_id} (이미 삭제되었거나 없음)")
                    # 이미 삭제되었으면 성공으로 처리
                    await session.commit()
                    return
                
                # 댓글 삭제
                delete_query = delete(CanvasCommentThread).where(
                    CanvasCommentThread.thread_id == int(thread_id),
                    CanvasCommentThread.layer_comment_id == int(layer_comment_id)
                )
                await session.execute(delete_query)
                
                await session.commit()
                
                logger.info(f"✅ 댓글 MySQL 삭제 완료: thread_id={thread_id}, layer_comment_id={layer_comment_id}")
                
            except Exception as e:
                await session.rollback()
                error_msg = str(e)
                logger.error(f"❌ 댓글 MySQL 삭제 실패: {error_msg}")
                
                import traceback
                logger.error(traceback.format_exc())
                logger.error(f"❌ 예상치 못한 에러 발생. 삭제를 건너뜁니다.")
                return
    
    async def _handle_canvas_comment_moved(self, data: Dict[str, Any]):
        """
        말풍선 위치 이동 이벤트 처리 (MySQL 업데이트)
        """
        logger.info(f"📥 _handle_canvas_comment_moved 호출")
        logger.info(f"🔍 받은 전체 데이터: {data}")
        
        comment_data = data.get("data", {})
        logger.info(f"🔍 comment_data: {comment_data}")
        
        layer_comment_id = comment_data.get("layer_comment_id")
        new_x = comment_data.get("new_x")
        new_y = comment_data.get("new_y")
        
        logger.info(f"🔍 데이터 파싱: layer_comment_id={layer_comment_id}, new_x={new_x}, new_y={new_y}")
        
        if not all([layer_comment_id, new_x is not None, new_y is not None]):
            logger.warning(f"⚠️ 필수 데이터가 누락되었습니다: layer_comment_id={layer_comment_id}, new_x={new_x}, new_y={new_y}")
            logger.warning(f"⚠️ 받은 전체 데이터: {data}")
            logger.warning(f"⚠️ comment_data 내용: {comment_data}")
            return
        
        logger.info(f"✅ 필수 데이터 검증 완료: layer_comment_id={layer_comment_id}, new_x={new_x}, new_y={new_y}")
        
        async with AsyncSessionLocal() as session:
            try:
                from models.canvas import CanvasLayerComment
                from sqlalchemy import select, update
                
                # 말풍선 존재 확인
                comment_check = select(CanvasLayerComment).where(
                    CanvasLayerComment.layer_comment_id == int(layer_comment_id)
                )
                comment_result = await session.execute(comment_check)
                comment = comment_result.scalar_one_or_none()
                
                if not comment:
                    logger.warning(f"⚠️ 이동할 말풍선이 존재하지 않음: layer_comment_id={layer_comment_id} (이미 삭제되었거나 없음)")
                    # 이미 삭제되었으면 성공으로 처리
                    await session.commit()
                    return
                
                # 말풍선 위치 업데이트
                update_query = update(CanvasLayerComment).where(
                    CanvasLayerComment.layer_comment_id == int(layer_comment_id)
                ).values(
                    x=float(new_x),
                    y=float(new_y)
                )
                
                await session.execute(update_query)
                await session.commit()
                
                logger.info(f"✅ 말풍선 위치 MySQL 업데이트 완료: layer_comment_id={layer_comment_id}, new_x={new_x}, new_y={new_y}")
                
            except Exception as e:
                await session.rollback()
                error_msg = str(e)
                logger.error(f"❌ 말풍선 위치 MySQL 업데이트 실패: {error_msg}")
                
                import traceback
                logger.error(traceback.format_exc())
                logger.error(f"❌ 예상치 못한 에러 발생. 업데이트를 건너뜁니다.")
                return
    
    async def _handle_comment_thread_updated(self, data: Dict[str, Any]):
        """
        댓글 수정 이벤트 처리 (MySQL 업데이트)
        """
        logger.info(f"📥 _handle_comment_thread_updated 호출")
        logger.info(f"🔍 받은 전체 데이터: {data}")
        
        comment_data = data.get("data", {})
        logger.info(f"🔍 comment_data: {comment_data}")
        
        layer_comment_id = comment_data.get("layer_comment_id")
        thread_id = comment_data.get("thread_id")
        new_content = comment_data.get("new_content")
        
        logger.info(f"🔍 데이터 파싱: layer_comment_id={layer_comment_id}, thread_id={thread_id}, new_content={new_content}")
        
        if not all([layer_comment_id, thread_id, new_content]):
            logger.warning(f"⚠️ 필수 데이터가 누락되었습니다: layer_comment_id={layer_comment_id}, thread_id={thread_id}, new_content={new_content}")
            logger.warning(f"⚠️ 받은 전체 데이터: {data}")
            logger.warning(f"⚠️ comment_data 내용: {comment_data}")
            return
        
        logger.info(f"✅ 필수 데이터 검증 완료: layer_comment_id={layer_comment_id}, thread_id={thread_id}")
        
        async with AsyncSessionLocal() as session:
            try:
                from models.canvas import CanvasCommentThread
                from sqlalchemy import select, update
                
                # 댓글 존재 확인
                thread_check = select(CanvasCommentThread).where(
                    CanvasCommentThread.thread_id == int(thread_id),
                    CanvasCommentThread.layer_comment_id == int(layer_comment_id)
                )
                thread_result = await session.execute(thread_check)
                thread = thread_result.scalar_one_or_none()
                
                if not thread:
                    logger.warning(f"⚠️ 수정할 댓글이 존재하지 않음: thread_id={thread_id}, layer_comment_id={layer_comment_id} (이미 삭제되었거나 없음)")
                    # 이미 삭제되었으면 성공으로 처리
                    await session.commit()
                    return
                
                # 댓글 내용 업데이트
                update_query = update(CanvasCommentThread).where(
                    CanvasCommentThread.thread_id == int(thread_id),
                    CanvasCommentThread.layer_comment_id == int(layer_comment_id)
                ).values(
                    content=str(new_content)
                )
                
                logger.info(f"🔍 업데이트 쿼리 실행 전: thread_id={thread_id}, layer_comment_id={layer_comment_id}, new_content={new_content[:50]}...")
                result = await session.execute(update_query)
                logger.info(f"🔍 업데이트 쿼리 실행 결과: rowcount={result.rowcount}")
                
                await session.commit()
                logger.info(f"🔍 커밋 완료")
                
                # 업데이트 확인: 실제로 DB에 반영되었는지 확인 (새 세션에서)
                from db.database import AsyncSessionLocal as NewAsyncSessionLocal
                async with NewAsyncSessionLocal() as verify_session:
                    verify_query = select(CanvasCommentThread).where(
                        CanvasCommentThread.thread_id == int(thread_id),
                        CanvasCommentThread.layer_comment_id == int(layer_comment_id)
                    )
                    verify_result = await verify_session.execute(verify_query)
                    verified_thread = verify_result.scalar_one_or_none()
                    
                    if verified_thread:
                        logger.info(f"✅ 댓글 MySQL 업데이트 완료 및 확인: thread_id={thread_id}, layer_comment_id={layer_comment_id}, updated_content={verified_thread.content[:50]}...")
                    else:
                        logger.error(f"❌ 댓글 업데이트 후 확인 실패: thread_id={thread_id}, layer_comment_id={layer_comment_id}를 찾을 수 없음")
                
            except Exception as e:
                await session.rollback()
                error_msg = str(e)
                logger.error(f"❌ 댓글 MySQL 업데이트 실패: {error_msg}")
                
                import traceback
                logger.error(traceback.format_exc())
                logger.error(f"❌ 예상치 못한 에러 발생. 업데이트를 건너뜁니다.")
                return
    
    async def _handle_canvas_object_deleted(self, data: Dict[str, Any]):
        """
        캔버스 객체 삭제 이벤트 처리
        
        Args:
            data: 캔버스 삭제 이벤트 데이터 {
                "event_type": "canvas_object_deleted",
                "canvas_id": int,
                "data": {
                    "layer_id": int,
                    "user_id": int,
                    "object_id": int  # canvas_layer_object_id
                },
                "timestamp": str
            }
        """
        try:
            logger.info(f"🗑️ 캔버스 객체 삭제 이벤트 처리 시작: {data}")
            
            canvas_id = data.get("canvas_id")
            object_data = data.get("data", {})
            
            layer_id = object_data.get("layer_id")
            user_id = object_data.get("user_id")
            object_id = object_data.get("object_id")  # canvas_layer_object_id
            
            logger.info(f"🔍 삭제 데이터 파싱: canvas_id={canvas_id}, layer_id={layer_id}, user_id={user_id}, object_id={object_id}")
            logger.info(f"🔍 전체 object_data: {object_data}")
            
            try:
                canvas_id = int(canvas_id) if canvas_id else None
            except (ValueError, TypeError):
                canvas_id = None
            
            if not all([canvas_id, layer_id, object_id]):
                logger.warning(f"⚠️ 필수 데이터가 누락되었습니다: canvas_id={canvas_id}, layer_id={layer_id}, object_id={object_id}")
                logger.warning(f"⚠️ 받은 전체 데이터: {data}")
                return
            
            # MySQL에서 CanvasLayerObject 삭제
            async with AsyncSessionLocal() as session:
                try:
                    from models.canvas import CanvasLayerObject, CanvasLayer
                    from sqlalchemy import delete, select
                    
                    # 먼저 레이어 소유자 확인 (보안)
                    layer_query = select(CanvasLayer).where(
                        CanvasLayer.canvas_layer_id == int(layer_id)
                    )
                    layer_result = await session.execute(layer_query)
                    layer = layer_result.scalar_one_or_none()
                    
                    if not layer:
                        logger.warning(f"⚠️ 레이어를 찾을 수 없음: layer_id={layer_id}")
                        return
                    
                    # 레이어 소유자와 요청자가 일치하는지 확인
                    if layer.user_id != int(user_id):
                        logger.warning(f"⚠️ 삭제 권한 없음: 레이어 소유자={layer.user_id}, 요청자={user_id}, layer_id={layer_id}, object_id={object_id}")
                        return
                    
                    # 삭제 전 객체 존재 확인 (디버깅용)
                    check_query = select(CanvasLayerObject).where(
                        CanvasLayerObject.canvas_layer_object_id == int(object_id),
                        CanvasLayerObject.canvas_layer_id == int(layer_id)
                    )
                    check_result = await session.execute(check_query)
                    existing_object = check_result.scalar_one_or_none()
                    
                    if not existing_object:
                        logger.warning(f"⚠️ 삭제할 객체를 찾을 수 없음: canvas_id={canvas_id}, layer_id={layer_id}, object_id={object_id}")
                        logger.warning(f"⚠️ 이미 삭제되었거나 존재하지 않는 객체일 수 있습니다.")
                        return
                    
                    logger.info(f"🔍 삭제할 객체 확인: object_id={object_id}, object_type={existing_object.object_type}, layer_id={layer_id}")
                    
                    # 객체 삭제
                    delete_stmt = delete(CanvasLayerObject).where(
                        CanvasLayerObject.canvas_layer_object_id == int(object_id),
                        CanvasLayerObject.canvas_layer_id == int(layer_id)
                    )
                    
                    result = await session.execute(delete_stmt)
                    await session.commit()
                    
                    deleted_count = result.rowcount
                    
                    if deleted_count > 0:
                        logger.info(f"✅ 캔버스 객체 MySQL 삭제 완료: canvas_id={canvas_id}, layer_id={layer_id}, object_id={object_id}, user_id={user_id}, deleted_count={deleted_count}")
                    else:
                        logger.error(f"❌ 삭제 쿼리 실행했지만 삭제된 행이 없음: canvas_id={canvas_id}, layer_id={layer_id}, object_id={object_id}")
                    
                except Exception as e:
                    await session.rollback()
                    logger.error(f"❌ 캔버스 객체 MySQL 삭제 실패: {e}")
                    import traceback
                    logger.error(traceback.format_exc())
                    raise
                    
        except Exception as e:
            logger.error(f"❌ 캔버스 객체 삭제 이벤트 처리 실패: {e}")
            import traceback
            logger.error(traceback.format_exc())
    
    async def _handle_canvas_object_moved(self, data: Dict[str, Any]):
        """
        캔버스 객체 위치 이동 이벤트 처리
        
        Args:
            data: 캔버스 이동 이벤트 데이터 {
                "event_type": "canvas_object_moved",
                "canvas_id": int,
                "data": {
                    "layer_id": int,
                    "user_id": int,
                    "object_id": int,  # canvas_layer_object_id
                    "new_x": int,
                    "new_y": int
                },
                "timestamp": str
            }
        """
        try:
            logger.info(f"📍 캔버스 객체 이동 이벤트 처리 시작: {data}")
            
            canvas_id = data.get("canvas_id")
            object_data = data.get("data", {})
            
            layer_id = object_data.get("layer_id")
            user_id = object_data.get("user_id")
            object_id = object_data.get("object_id")  # canvas_layer_object_id
            new_x = object_data.get("new_x")
            new_y = object_data.get("new_y")
            new_points = object_data.get("new_points")  # PEN 타입인 경우 이동된 points 배열
            
            logger.info(f"🔍 이동 데이터 파싱: canvas_id={canvas_id}, layer_id={layer_id}, user_id={user_id}, object_id={object_id}, new_x={new_x}, new_y={new_y}, has_points={new_points is not None}")
            logger.debug(f"🔍 전체 object_data: {object_data}")
            
            try:
                canvas_id = int(canvas_id) if canvas_id else None
            except (ValueError, TypeError):
                canvas_id = None
            
            if not all([canvas_id, layer_id, object_id, new_x is not None, new_y is not None]):
                logger.warning(f"⚠️ 필수 데이터가 누락되었습니다: canvas_id={canvas_id}, layer_id={layer_id}, object_id={object_id}, new_x={new_x}, new_y={new_y}")
                logger.warning(f"⚠️ 받은 전체 데이터: {data}")
                return
            
            # MySQL에서 CanvasLayerObject 위치 업데이트
            async with AsyncSessionLocal() as session:
                try:
                    from models.canvas import CanvasLayerObject, CanvasLayer
                    from sqlalchemy import update, select
                    
                    # 먼저 레이어 소유자 확인 (보안)
                    layer_query = select(CanvasLayer).where(
                        CanvasLayer.canvas_layer_id == int(layer_id)
                    )
                    layer_result = await session.execute(layer_query)
                    layer = layer_result.scalar_one_or_none()
                    
                    if not layer:
                        logger.warning(f"⚠️ 레이어를 찾을 수 없음: layer_id={layer_id}")
                        return
                    
                    # 레이어 소유자와 요청자가 일치하는지 확인
                    if layer.user_id != int(user_id):
                        logger.warning(f"⚠️ 이동 권한 없음: 레이어 소유자={layer.user_id}, 요청자={user_id}, layer_id={layer_id}, object_id={object_id}")
                        return
                    
                    # 업데이트 전 객체 존재 확인 (디버깅용)
                    check_query = select(CanvasLayerObject).where(
                        CanvasLayerObject.canvas_layer_object_id == int(object_id),
                        CanvasLayerObject.canvas_layer_id == int(layer_id)
                    )
                    check_result = await session.execute(check_query)
                    existing_object = check_result.scalar_one_or_none()
                    
                    if not existing_object:
                        logger.warning(f"⚠️ 이동할 객체를 찾을 수 없음: canvas_id={canvas_id}, layer_id={layer_id}, object_id={object_id}")
                        logger.warning(f"⚠️ 이미 삭제되었거나 존재하지 않는 객체일 수 있습니다.")
                        return
                    
                    logger.info(f"🔍 이동할 객체 확인: object_id={object_id}, object_type={existing_object.object_type}, layer_id={layer_id}, 현재 위치: x={existing_object.x}, y={existing_object.y}, has_points={existing_object.points is not None}")
                    
                    # 객체 위치 업데이트 (PEN 타입인 경우 points도 함께 업데이트)
                    update_values = {
                        'x': float(new_x),
                        'y': float(new_y)
                    }
                    
                    # PEN 타입인 경우 points 배열도 업데이트 (반드시 업데이트)
                    if existing_object.object_type == 'PEN':
                        if new_points is not None and len(new_points) > 0:
                            # SQLAlchemy JSON 컬럼은 Python 리스트를 직접 받아서 자동으로 JSON으로 변환
                            # json.dumps를 사용하면 이중 인코딩이 발생하므로 직접 리스트 전달
                            update_values['points'] = new_points
                            logger.info(f"🔍 PEN 타입 객체 points 업데이트: points_count={len(new_points)}")
                        else:
                            logger.warning(f"⚠️ PEN 타입 객체인데 new_points가 없음: object_id={object_id}, new_points={new_points}")
                            # new_points가 없으면 기존 points를 offset만큼 이동 (하위 호환성)
                            if existing_object.points:
                                import json
                                try:
                                    # existing_object.points는 이미 JSON이거나 Python 리스트일 수 있음
                                    if isinstance(existing_object.points, str):
                                        existing_points = json.loads(existing_object.points)
                                    else:
                                        existing_points = existing_object.points
                                    
                                    if existing_points and len(existing_points) > 0:
                                        # 첫 번째 점을 기준으로 offset 계산
                                        first_point = existing_points[0]
                                        offset_x = float(new_x) - (first_point.get('x', 0) if isinstance(first_point, dict) else first_point.x if hasattr(first_point, 'x') else 0)
                                        offset_y = float(new_y) - (first_point.get('y', 0) if isinstance(first_point, dict) else first_point.y if hasattr(first_point, 'y') else 0)
                                        
                                        # 모든 점을 offset만큼 이동
                                        updated_points = []
                                        for point in existing_points:
                                            if isinstance(point, dict):
                                                updated_points.append({
                                                    'x': point.get('x', 0) + offset_x,
                                                    'y': point.get('y', 0) + offset_y
                                                })
                                            else:
                                                updated_points.append({
                                                    'x': (point.x if hasattr(point, 'x') else 0) + offset_x,
                                                    'y': (point.y if hasattr(point, 'y') else 0) + offset_y
                                                })
                                        
                                        # SQLAlchemy JSON 컬럼은 Python 리스트를 직접 받아서 자동으로 JSON으로 변환
                                        update_values['points'] = updated_points
                                        logger.info(f"🔍 PEN 타입 객체 points offset 계산 업데이트: points_count={len(updated_points)}, offset=({offset_x}, {offset_y})")
                                except Exception as e:
                                    logger.error(f"❌ 기존 points 파싱 실패: {e}")
                    
                    update_stmt = update(CanvasLayerObject).where(
                        CanvasLayerObject.canvas_layer_object_id == int(object_id),
                        CanvasLayerObject.canvas_layer_id == int(layer_id)
                    ).values(**update_values)
                    
                    result = await session.execute(update_stmt)
                    await session.commit()
                    
                    updated_count = result.rowcount
                    
                    if updated_count > 0:
                        logger.info(f"✅ 캔버스 객체 MySQL 위치 업데이트 완료: canvas_id={canvas_id}, layer_id={layer_id}, object_id={object_id}, new_x={new_x}, new_y={new_y}, user_id={user_id}, updated_count={updated_count}, has_points={'points' in update_values}")
                    else:
                        logger.error(f"❌ 업데이트 쿼리 실행했지만 업데이트된 행이 없음: canvas_id={canvas_id}, layer_id={layer_id}, object_id={object_id}")
                    
                except Exception as e:
                    await session.rollback()
                    logger.error(f"❌ 캔버스 객체 MySQL 위치 업데이트 실패: {e}")
                    import traceback
                    logger.error(traceback.format_exc())
                    raise
                    
        except Exception as e:
            logger.error(f"❌ 캔버스 객체 이동 이벤트 처리 실패: {e}")
            import traceback
            logger.error(traceback.format_exc())
            self.stats["errors"] += 1
    
    async def _handle_user_event(self, data: Dict[str, Any]):
        """
        사용자 이벤트 처리 (입장/퇴장) - user-events 토픽 전용
        
        참고: user_deleted는 user-events-topic 토픽에서 직접 처리
        
        Args:
            data: 이벤트 데이터
        """
        try:
            # event_type 필드 사용 (user-events 토픽은 event_type 사용)
            event_type = data.get("event_type", "unknown")
            user_id = data.get("user_id", "unknown")
            project_id = data.get("room_id", "unknown")
            
            logger.info(f"📨 사용자 이벤트 처리: event_type={event_type}, user_id={user_id}, project_id={project_id}")
            logger.debug(f"📨 전체 이벤트 데이터: {data}")
            
            if event_type == "user_joined":
                await self._process_user_joined(data)
            elif event_type == "user_left":
                await self._process_user_left(data)
            else:
                logger.warning(f"⚠️ 알 수 없는 이벤트 타입: {event_type}, data={data}")
            
        except Exception as e:
            logger.error(f"❌ 사용자 이벤트 처리 실패: {e}")
            self.stats["errors"] += 1
    
    async def _process_user_joined(self, data: Dict[str, Any]):
        """사용자 입장 처리"""
        try:
            user_id = data.get("user_id")
            project_id = data.get("room_id")
            
            logger.info(f"📨 사용자 입장: {user_id} in {project_id}")
            
            # TODO: 사용자 온라인 상태 업데이트
            # await self._update_user_online_status(user_id, True)
            
        except Exception as e:
            logger.error(f"❌ 사용자 입장 처리 실패: {e}")
            pass
    
    async def _process_user_left(self, data: Dict[str, Any]):
        """사용자 퇴장 처리"""
        try:
            user_id = data.get("user_id")
            project_id = data.get("room_id")
            
            logger.info(f"📨 사용자 퇴장: {user_id} in {project_id}")
            
            # TODO: 사용자 오프라인 상태 업데이트
            # await self._update_user_online_status(user_id, False)
            
        except Exception as e:
            logger.error(f"❌ 사용자 퇴장 처리 실패: {e}")
            pass
    
    async def _handle_user_deleted(self, data: Dict[str, Any]):
        """
        회원 탈퇴 이벤트 처리
        
        처리 항목:
        1. 방장인 프로젝트 조회 및 처리 (권한 위임 또는 프로젝트 삭제)
        2. 프로젝트 멤버 삭제
        3. 프로젝트 초대 삭제
        4. 프로젝트 member_count 감소
        5. chat-producer에 HTTP API 호출 (Redis 정리 + Socket.IO 연결 해제)
        
        참고: users.is_deleted는 auth-service에서 처리
        
        Args:
            data: 이벤트 데이터 {
                "event": "user_deleted",
                "user_id": int
            }
        """
        try:
            user_id = data.get("user_id")
            
            if not user_id:
                logger.error("❌ [회원 탈퇴] user_id가 없습니다.")
                return
            
            # user_id를 정수로 변환
            try:
                user_id = int(user_id)
            except (ValueError, TypeError):
                logger.error(f"❌ [회원 탈퇴] 유효하지 않은 user_id: {user_id}")
                return
            
            logger.info(f"🗑️ [회원 탈퇴] 처리 시작: user_id={user_id}")
            
            # 트랜잭션 시작
            async with AsyncSessionLocal() as session:
                try:
                    # 1. 해당 사용자가 방장인 프로젝트 조회
                    owner_projects_query = select(Project).where(
                        Project.owner_id == user_id
                    )
                    owner_projects_result = await session.execute(owner_projects_query)
                    owner_projects = owner_projects_result.scalars().all()
                    
                    logger.info(f"🔍 [회원 탈퇴] 방장인 프로젝트 개수: {len(owner_projects)}개")
                    
                    # 2. 방장인 프로젝트 처리 (권한 위임 또는 삭제)
                    for project in owner_projects:
                        await self._handle_owner_project_deletion(session, project, user_id)
                    
                    # 3. 프로젝트 member_count 감소 (해당 사용자가 멤버였던 모든 프로젝트)
                    # 먼저 해당 사용자가 멤버였던 프로젝트 ID 목록 조회 (멤버 삭제 전에 조회해야 함)
                    member_projects_query = select(ProjectMember.project_id).where(
                        ProjectMember.user_id == user_id
                    ).distinct()
                    member_projects_result = await session.execute(member_projects_query)
                    member_project_ids = [row[0] for row in member_projects_result.all()]
                    
                    # 각 프로젝트의 member_count 감소
                    if member_project_ids:
                        for project_id in member_project_ids:
                            # 현재 member_count 조회
                            project_query = select(Project).where(
                                Project.project_id == project_id
                            )
                            project_result = await session.execute(project_query)
                            project = project_result.scalar_one_or_none()
                            
                            if project:
                                # member_count가 0보다 크면 감소
                                new_count = max(0, (project.member_count or 0) - 1)
                                update_count_query = update(Project).where(
                                    Project.project_id == project_id
                                ).values(member_count=new_count)
                                await session.execute(update_count_query)
                                logger.debug(f"📊 [회원 탈퇴] 프로젝트 member_count 감소: project_id={project_id}, {project.member_count} -> {new_count}")
                        
                        logger.info(f"📊 [회원 탈퇴] 프로젝트 member_count 감소 완료: {len(member_project_ids)}개 프로젝트")
                    
                    # 4. 프로젝트 멤버 삭제
                    delete_members_query = delete(ProjectMember).where(
                        ProjectMember.user_id == user_id
                    )
                    members_result = await session.execute(delete_members_query)
                    deleted_members_count = members_result.rowcount
                    logger.info(f"🗑️ [회원 탈퇴] 프로젝트 멤버 삭제: {deleted_members_count}개")
                    
                    # 5. 프로젝트 초대 삭제 (sender_id 또는 receiver_id가 해당 사용자인 경우)
                    delete_invites_query = delete(ProjectInvite).where(
                        or_(
                            ProjectInvite.sender_id == user_id,
                            ProjectInvite.receiver_id == user_id
                        )
                    )
                    invites_result = await session.execute(delete_invites_query)
                    deleted_invites_count = invites_result.rowcount
                    logger.info(f"🗑️ [회원 탈퇴] 프로젝트 초대 삭제: {deleted_invites_count}개")
                    
                    # 트랜잭션 커밋
                    await session.commit()
                    
                    logger.info(f"✅ [회원 탈퇴] MySQL 처리 완료: user_id={user_id}")
                    
                    # 6. chat-producer에 HTTP API 호출 (Redis 정리 + Socket.IO 연결 해제)
                    await self._notify_chat_producer_user_deleted(user_id)
                    
                    logger.info(f"✅ [회원 탈퇴] 전체 처리 완료: user_id={user_id}")
                    
                except Exception as e:
                    await session.rollback()
                    logger.error(f"❌ [회원 탈퇴] 처리 실패: user_id={user_id}, error={e}")
                    import traceback
                    logger.error(traceback.format_exc())
                    raise
                    
        except Exception as e:
            logger.error(f"❌ [회원 탈퇴] 전체 처리 실패: user_id={data.get('user_id')}, error={e}")
            import traceback
            logger.error(traceback.format_exc())
            self.stats["errors"] += 1
    
    async def _handle_owner_project_deletion(self, session: AsyncSession, project: Project, deleted_user_id: int):
        """
        방장인 프로젝트 처리 (권한 위임 또는 프로젝트 삭제)
        
        Args:
            session: 데이터베이스 세션
            project: 방장인 프로젝트
            deleted_user_id: 탈퇴한 사용자 ID
        """
        try:
            project_id = project.project_id
            
            # 프로젝트의 다른 멤버 조회 (탈퇴 사용자 제외)
            other_members_query = select(ProjectMember).where(
                and_(
                    ProjectMember.project_id == project_id,
                    ProjectMember.user_id != deleted_user_id
                )
            ).order_by(ProjectMember.joined_at.asc())  # 가장 오래된 멤버부터
            
            other_members_result = await session.execute(other_members_query)
            other_members = other_members_result.scalars().all()
            
            if other_members:
                # 다른 멤버가 있으면 가장 오래된 멤버에게 권한 위임
                new_owner = other_members[0]
                new_owner_id = new_owner.user_id
                
                # 새 방장의 role을 OWNER로 변경
                update_owner_query = update(ProjectMember).where(
                    ProjectMember.project_member_id == new_owner.project_member_id
                ).values(role=MemberRole.OWNER)
                await session.execute(update_owner_query)
                
                # 프로젝트의 owner_id 업데이트
                update_project_query = update(Project).where(
                    Project.project_id == project_id
                ).values(owner_id=new_owner_id)
                await session.execute(update_project_query)
                
                logger.info(f"👑 [회원 탈퇴] 방장 권한 위임: project_id={project_id}, 기존 방장={deleted_user_id}, 새 방장={new_owner_id}")
            else:
                # 다른 멤버가 없으면 프로젝트 삭제
                # 프로젝트 멤버 먼저 삭제 (외래키 제약조건)
                delete_project_members_query = delete(ProjectMember).where(
                    ProjectMember.project_id == project_id
                )
                await session.execute(delete_project_members_query)
                
                # 프로젝트 초대 삭제
                delete_project_invites_query = delete(ProjectInvite).where(
                    ProjectInvite.project_id == project_id
                )
                await session.execute(delete_project_invites_query)
                
                # 프로젝트 삭제
                delete_project_query = delete(Project).where(
                    Project.project_id == project_id
                )
                await session.execute(delete_project_query)
                
                logger.info(f"🗑️ [회원 탈퇴] 프로젝트 삭제: project_id={project_id} (멤버 없음)")
                
        except Exception as e:
            logger.error(f"❌ [회원 탈퇴] 방장 프로젝트 처리 실패: project_id={project.project_id}, error={e}")
            import traceback
            logger.error(traceback.format_exc())
            raise
    
    async def _notify_chat_producer_user_deleted(self, user_id: int):
        """
        chat-producer에 회원 탈퇴 알림 (Redis 정리 + Socket.IO 연결 해제)
        
        Args:
            user_id: 탈퇴한 사용자 ID
        """
        try:
            # CHAT_PRODUCER_URL 환경 변수 확인
            chat_producer_url = os.getenv("CHAT_PRODUCER_URL", "http://localhost:8001")
            base_url = chat_producer_url.rstrip('/')
            
            # URL 구성
            # CHAT_PRODUCER_URL이 이미 /api로 끝나면 /chat/users/{user_id}/cleanup만 추가
            if base_url.endswith('/api'):
                cleanup_url = f"{base_url}/chat/users/{user_id}/cleanup"
            elif base_url.endswith('/api/chat'):
                cleanup_url = f"{base_url}/users/{user_id}/cleanup"
            else:
                # /api가 없으면 /api/chat/users/{user_id}/cleanup 추가
                cleanup_url = f"{base_url}/api/chat/users/{user_id}/cleanup"
            
            logger.info(f"📞 [회원 탈퇴] chat-producer API 호출 시작: user_id={user_id}, URL={cleanup_url}")
            
            # HTTP 요청 (타임아웃 10초)
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(cleanup_url)
                
                if response.status_code == 200:
                    result = response.json()
                    logger.info(f"✅ [회원 탈퇴] chat-producer API 호출 성공: user_id={user_id}, result={result}")
                else:
                    logger.warning(f"⚠️ [회원 탈퇴] chat-producer API 호출 실패: user_id={user_id}, status_code={response.status_code}, response={response.text}")
                    
        except httpx.TimeoutException:
            logger.warning(f"⚠️ [회원 탈퇴] chat-producer API 호출 타임아웃: user_id={user_id}, URL={cleanup_url}")
        except httpx.RequestError as e:
            logger.warning(f"⚠️ [회원 탈퇴] chat-producer API 호출 실패 (네트워크 오류): user_id={user_id}, error={e}")
        except Exception as e:
            logger.warning(f"⚠️ [회원 탈퇴] chat-producer API 호출 실패: user_id={user_id}, error={e}")
            import traceback
            logger.warning(traceback.format_exc())
            # API 호출 실패는 치명적이지 않으므로 로그만 남기고 계속 진행
    
    async def stop_consumer(self):
        """
        Kafka Consumer 중지
        
        Consumer를 안전하게 중지합니다.
        """
        try:
            self.running = False
            
            if self.consumer:
                self.consumer.close()
                logger.info("✅ Kafka Consumer 연결 종료")
            
            logger.info("🛑 Kafka Consumer가 중지되었습니다.")
            
        except Exception as e:
            logger.error(f"❌ Kafka Consumer 종료 실패: {e}")
            pass
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Consumer 통계 반환
        
        Returns:
            Dict[str, Any]: Consumer 통계 정보
        """
        return {
            "status": "running" if self.running else "stopped",
            "stats": self.stats,
            "kafka_broker": KAFKA_BROKER_URL,
            "topics": [KAFKA_TOPIC_CHAT, KAFKA_TOPIC_USER_EVENTS, KAFKA_TOPIC_CANVAS, KAFKA_TOPIC_USER_EVENTS_TOPIC]
        }

# 전역 Consumer 인스턴스
_kafka_consumer = None

def get_chat_consumer():
    """
    Kafka Consumer Service 싱글톤 인스턴스 반환
    
    Returns:
        KafkaConsumerService: Consumer Service 인스턴스
    """
    global _kafka_consumer
    if _kafka_consumer is None:
        _kafka_consumer = KafkaConsumerService()
    return _kafka_consumer

async def stop_chat_consumer():
    """
    Kafka Consumer Service 연결 종료
    """
    global _kafka_consumer
    if _kafka_consumer:
        await _kafka_consumer.stop_consumer()
        _kafka_consumer = None
