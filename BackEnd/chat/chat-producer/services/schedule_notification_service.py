"""
스케줄 알림 서비스 (chat-producer)
==================================

Socket.IO 연결 성공 시 스케줄 알림을 처리하는 서비스입니다.
- DB에서 직접 스케줄 조회
- 알림 생성 및 DB 저장 (chat-producer 로컬 DB에 직접 저장)
- Socket.IO로 실시간 브로드캐스트
"""

import httpx
import logging
from typing import Dict, List, Optional
from datetime import datetime, date
import sys
from pathlib import Path
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

# BackEnd 디렉토리를 Python path에 추가
project_root = Path(__file__).parent.parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from core.config import settings
from db.database import AsyncSessionLocal
from models.schedule import Schedule
from models.notification import Notification, NotificationType


class ScheduleNotificationService:
    """스케줄 알림 관련 서비스 (chat-producer)"""
    
    @staticmethod
    def _get_auth_service_url() -> str:
        """
        auth-service URL 가져오기 (알림 저장용)
        
        Returns:
            str: auth-service API URL
        """
        if settings.AUTH_SERVICE_URL:
            auth_service_url = settings.AUTH_SERVICE_URL
        else:
            # 로컬 개발 환경용 기본값
            auth_service_url = "http://localhost:8000"
            logger.warning(f"⚠️ AUTH_SERVICE_URL이 설정되지 않아 로컬 개발용 기본값 사용: {auth_service_url}")
        
        base_url = auth_service_url.rstrip('/')
        
        # AUTH_SERVICE_URL에 이미 /api가 포함되어 있는지 확인
        if base_url.endswith('/api'):
            return base_url + "/auth"
        elif base_url.endswith('/api/auth'):
            return base_url
        else:
            return base_url + "/api/auth"
    
    @staticmethod
    async def get_user_schedules(user_id: int, token: str) -> Dict:
        """
        DB에서 직접 사용자의 스케줄 목록 조회
        
        Args:
            user_id: 사용자 ID
            token: JWT 토큰 (사용하지 않지만 호환성을 위해 유지)
            
        Returns:
            Dict: {
                "total_count": int,
                "ending_today_count": int,
                "schedules": List[Dict],
                "ending_today": List[Dict]
            }
        """
        try:
            logger.info(f"📅 [스케줄 조회] DB에서 직접 조회: user_id={user_id}")
            
            async with AsyncSessionLocal() as db:
                # 사용자의 모든 스케줄 조회 (user_id로 필터링)
                query = select(Schedule).where(Schedule.user_id == user_id)
                result = await db.execute(query)
                schedules_orm = result.scalars().all()
                
                # ORM 객체를 딕셔너리로 변환
                schedules = []
                for schedule in schedules_orm:
                    schedules.append({
                        "schedule_id": schedule.schedule_id,
                        "id": schedule.schedule_id,  # 호환성을 위해
                        "project_id": schedule.project_id,
                        "user_id": schedule.user_id,
                        "name": schedule.name,
                        "color": schedule.color,
                        "description": schedule.description,
                        "start_date": schedule.start_date.isoformat() if schedule.start_date else None,
                        "end_date": schedule.end_date.isoformat() if schedule.end_date else None,
                        "created_at": schedule.created_at.isoformat() if schedule.created_at else None,
                        "updated_at": schedule.updated_at.isoformat() if schedule.updated_at else None,
                    })
                
                # 오늘 끝나는 스케줄 필터링
                ending_today = ScheduleNotificationService.filter_schedules_ending_today(schedules)
                
                logger.info(f"✅ [스케줄 조회] 성공: user_id={user_id}, 전체 {len(schedules)}개, 오늘 끝나는 일정 {len(ending_today)}개")
                return {
                    "total_count": len(schedules),
                    "ending_today_count": len(ending_today),
                    "schedules": schedules,
                    "ending_today": ending_today
                }
        except Exception as e:
            logger.error(f"❌ [스케줄 조회] 오류: user_id={user_id}, error={e}")
            import traceback
            logger.error(traceback.format_exc())
            return {
                "total_count": 0,
                "ending_today_count": 0,
                "schedules": [],
                "ending_today": []
            }
    
    @staticmethod
    def filter_schedules_ending_today(schedules: List[Dict]) -> List[Dict]:
        """
        오늘 끝나는 스케줄만 필터링
        
        Args:
            schedules: 스케줄 목록 (Dict 리스트)
            
        Returns:
            List[Dict]: 오늘 끝나는 스케줄 목록
        """
        today = date.today()
        ending_today = []
        
        for schedule in schedules:
            if not schedule.get('end_date'):
                continue
            
            try:
                # ISO 형식 문자열을 date 객체로 변환
                end_date_str = schedule.get('end_date')
                if isinstance(end_date_str, str):
                    end_date = datetime.fromisoformat(end_date_str.replace('Z', '+00:00')).date()
                else:
                    continue
                
                if end_date == today:
                    ending_today.append(schedule)
                    logger.info(f"📅 [스케줄 필터링] 오늘 끝나는 일정: schedule_id={schedule.get('id')}, name={schedule.get('name')}, end_date={end_date}")
            except Exception as e:
                logger.warning(f"⚠️ [스케줄 필터링] 날짜 파싱 실패: schedule_id={schedule.get('id')}, end_date={schedule.get('end_date')}, error={e}")
                continue
        
        logger.info(f"✅ [스케줄 필터링] 오늘 끝나는 일정: {len(ending_today)}개")
        return ending_today
    
    @staticmethod
    async def create_and_save_notifications(user_id: int, schedules: List[Dict], token: str) -> List[Dict]:
        """
        auth-service API를 호출하여 알림 생성 및 DB 저장
        
        Args:
            user_id: 사용자 ID
            schedules: 오늘 끝나는 스케줄 목록
            token: JWT 토큰
            
        Returns:
            List[Dict]: 생성된 알림 목록
        """
        notifications = []
        
        for schedule in schedules:
            try:
                # query-service 응답은 schedule_id 필드를 사용
                schedule_id = schedule.get('schedule_id') or schedule.get('id')
                schedule_name = schedule.get('name') or "일정"
                
                # schedule_name에서 "스케쥴 일정" 텍스트 제거
                if schedule_name:
                    schedule_name = schedule_name.replace("스케쥴 일정", "").replace("스케줄 일정", "").strip()
                    if not schedule_name:
                        schedule_name = "일정"
                
                if not schedule_id or not schedule.get('end_date'):
                    continue
                
                # end_date에서 시간 추출 (시:분)
                try:
                    end_date_str = schedule.get('end_date')
                    if isinstance(end_date_str, str):
                        end_datetime = datetime.fromisoformat(end_date_str.replace('Z', '+00:00'))
                        time_str = end_datetime.strftime("%H:%M")
                    else:
                        time_str = "종료"
                except Exception as e:
                    logger.warning(f"⚠️ [알림 생성] 시간 파싱 실패: schedule_id={schedule_id}, error={e}")
                    time_str = "종료"
                
                # 알림 내용 생성
                content = f"{schedule_name}이 오늘 {time_str}에 종료됩니다."
                
                # DB에 직접 알림 저장
                notification = await ScheduleNotificationService._save_notification_to_db(
                    user_id=user_id,
                    schedule_id=schedule_id,
                    title="일정 종료 알림",
                    content=content,
                    token=token
                )
                
                if notification:
                    notifications.append(notification)
                    logger.info(f"📝 [알림 생성] schedule_id={schedule_id}, content={content}")
                
            except Exception as e:
                logger.error(f"❌ [알림 생성] 실패: schedule_id={schedule.get('id') if schedule else None}, error={e}")
                continue
        
        logger.info(f"✅ [알림 생성] 완료: {len(notifications)}개")
        return notifications
    
    @staticmethod
    async def _get_existing_notification_schedule_ids(user_id: int, token: str) -> set:
        """
        DB에서 직접 이미 생성된 스케줄 알림의 schedule_id 목록 조회
        
        Args:
            user_id: 사용자 ID
            token: JWT 토큰 (사용하지 않지만 호환성을 위해 유지)
            
        Returns:
            set: 이미 알림이 생성된 schedule_id 집합
        """
        try:
            logger.info(f"🔍 [기존 알림 조회] DB에서 직접 조회: user_id={user_id}")
            
            async with AsyncSessionLocal() as db:
                # SCHEDULE_ENDING 타입이고 related_id가 있는 알림 조회
                query = select(Notification).where(
                    and_(
                        Notification.user_id == user_id,
                        Notification.type == NotificationType.SCHEDULE_ENDING,
                        Notification.related_id.isnot(None)
                    )
                )
                
                result = await db.execute(query)
                notifications = result.scalars().all()
                
                # related_id 수집
                schedule_ids = set()
                for notif in notifications:
                    if notif.related_id:
                        schedule_ids.add(notif.related_id)
                
                logger.info(f"✅ [기존 알림 조회] user_id={user_id}, schedule_id 개수={len(schedule_ids)}")
                return schedule_ids
        except Exception as e:
            logger.error(f"❌ [기존 알림 조회] 오류: user_id={user_id}, error={e}")
            import traceback
            logger.error(traceback.format_exc())
            return set()
    
    @staticmethod
    async def _get_all_unread_schedule_notifications(user_id: int, token: str) -> List[Dict]:
        """
        DB에서 직접 읽지 않은 모든 스케줄 알림 조회 (브로드캐스트용)
        
        Socket.IO 연결 시 읽지 않은 모든 스케줄 알림을 브로드캐스트하기 위해 사용
        
        Args:
            user_id: 사용자 ID
            token: JWT 토큰 (사용하지 않지만 호환성을 위해 유지)
            
        Returns:
            List[Dict]: 읽지 않은 스케줄 알림 목록
        """
        try:
            logger.info(f"📬 [읽지 않은 스케줄 알림 조회] DB에서 직접 조회: user_id={user_id}")
            
            async with AsyncSessionLocal() as db:
                # 읽지 않은 SCHEDULE_ENDING 타입 알림 조회
                query = select(Notification).where(
                    and_(
                        Notification.user_id == user_id,
                        Notification.type == NotificationType.SCHEDULE_ENDING,
                        Notification.is_read == False
                    )
                ).order_by(Notification.created_at.desc())
                
                result = await db.execute(query)
                notifications_orm = result.scalars().all()
                
                # ORM 객체를 딕셔너리로 변환
                schedule_notifications = []
                for notif in notifications_orm:
                    schedule_notifications.append({
                        "notification_id": notif.notification_id,
                        "user_id": notif.user_id,
                        "type": notif.type.value if notif.type else None,
                        "title": notif.title,
                        "content": notif.content,
                        "related_id": notif.related_id,
                        "is_read": notif.is_read,
                        "created_at": notif.created_at.isoformat() if notif.created_at else None,
                    })
                
                logger.info(f"✅ [읽지 않은 스케줄 알림 조회] user_id={user_id}, {len(schedule_notifications)}개")
                return schedule_notifications
        except Exception as e:
            logger.error(f"❌ [읽지 않은 스케줄 알림 조회] 오류: user_id={user_id}, error={e}")
            import traceback
            logger.error(traceback.format_exc())
            return []
    
    @staticmethod
    async def _save_notification_to_db(
        user_id: int,
        schedule_id: int,
        title: str,
        content: str,
        token: str
    ) -> Optional[Dict]:
        """
        DB에 직접 알림 저장 (chat-producer의 로컬 DB)
        
        Args:
            user_id: 사용자 ID
            schedule_id: 스케줄 ID
            title: 알림 제목
            content: 알림 내용
            token: JWT 토큰 (사용하지 않지만 호환성을 위해 유지)
            
        Returns:
            Optional[Dict]: 생성된 알림 정보
        """
        try:
            logger.info(f"📤 [알림 저장] DB에 직접 저장: user_id={user_id}, schedule_id={schedule_id}")
            
            async with AsyncSessionLocal() as db:
                # 알림 생성
                notification = Notification(
                    user_id=user_id,
                    type=NotificationType.SCHEDULE_ENDING,
                    title=title,
                    content=content,
                    related_id=schedule_id,
                    is_read=False
                )
                
                db.add(notification)
                await db.commit()
                await db.refresh(notification)
                
                logger.info(f"✅ [알림 저장] 성공: notification_id={notification.notification_id}, user_id={user_id}")
                
                return {
                    "notification_id": notification.notification_id,
                    "user_id": notification.user_id,
                    "type": notification.type.value if notification.type else None,
                    "title": notification.title,
                    "content": notification.content,
                    "related_id": notification.related_id,
                    "is_read": notification.is_read,
                    "created_at": notification.created_at.isoformat() if notification.created_at else None,
                }
        except Exception as e:
            logger.error(f"❌ [알림 저장] 오류: user_id={user_id}, schedule_id={schedule_id}, error={e}")
            import traceback
            logger.error(traceback.format_exc())
            return None
    
    @staticmethod
    async def check_and_broadcast_schedule_notifications(user_id: int, token: str, socketio_service) -> None:
        """
        Socket.IO 연결 성공 시 스케줄 알림 처리
        
        플로우:
        1. DB에서 직접 스케줄 조회
        2. 오늘 끝나는 스케줄 필터링 (get_user_schedules에서 이미 처리됨)
        3. DB에 직접 알림 생성 및 저장
        4. Socket.IO로 실시간 브로드캐스트
        
        Args:
            user_id: 사용자 ID
            token: JWT 토큰
            socketio_service: Socket.IO 서비스 인스턴스
        """
        logger.info(f"📅 [스케줄 알림] 시작: user_id={user_id}")
        
        try:
            # 1. 먼저 읽지 않은 기존 스케줄 알림 조회 (Socket.IO 연결 시 무조건 브로드캐스트)
            all_existing_notifications = await ScheduleNotificationService._get_all_unread_schedule_notifications(
                user_id=user_id,
                token=token
            )
            
            logger.info(f"📬 [스케줄 알림] 읽지 않은 기존 알림: {len(all_existing_notifications)}개")
            
            # 2. DB에서 직접 스케줄 조회 (오늘 끝나는 스케줄 필터링 포함)
            schedule_data = await ScheduleNotificationService.get_user_schedules(user_id, token)
            
            # 3. 오늘 끝나는 스케줄이 있는 경우 새 알림 생성
            ending_today = schedule_data.get('ending_today', []) if schedule_data else []
            new_notifications = []
            
            if ending_today:
                # 이미 알림이 생성된 스케줄인지 확인 (중복 방지)
                existing_notification_schedule_ids = await ScheduleNotificationService._get_existing_notification_schedule_ids(
                    user_id=user_id,
                    token=token
                )
                
                # 이미 알림이 있는 스케줄 제외
                new_schedules = [
                    s for s in ending_today 
                    if (s.get('schedule_id') or s.get('id')) not in existing_notification_schedule_ids
                ]
                
                if new_schedules:
                    logger.info(f"📝 [스케줄 알림] 새 알림 생성 대상: {len(new_schedules)}개")
                    
                    # 새 알림 생성 및 DB 저장
                    new_notifications = await ScheduleNotificationService.create_and_save_notifications(
                        user_id=user_id,
                        schedules=new_schedules,
                        token=token
                    )
                else:
                    logger.info(f"ℹ️ [스케줄 알림] 새 알림 생성 대상 없음: user_id={user_id}")
            else:
                logger.info(f"ℹ️ [스케줄 알림] 오늘 끝나는 일정이 없음: user_id={user_id}")
            
            # 4. 모든 알림 합치기 (기존 읽지 않은 알림 + 새로 생성된 알림)
            all_notifications = all_existing_notifications + new_notifications
            
            # 중복 제거 (notification_id 기준)
            seen_ids = set()
            unique_notifications = []
            for notif in all_notifications:
                notif_id = notif.get('notification_id')
                if notif_id and notif_id not in seen_ids:
                    seen_ids.add(notif_id)
                    unique_notifications.append(notif)
            
            logger.info(f"📬 [스케줄 알림] 브로드캐스트 대상: 기존 알림 {len(all_existing_notifications)}개, 새 알림 {len(new_notifications)}개, 총 {len(unique_notifications)}개 (중복 제거 후)")
            
            # 5. Socket.IO로 실시간 브로드캐스트
            if unique_notifications:
                for notification in unique_notifications:
                    try:
                        notification_payload = {
                            "notification_id": notification.get('notification_id'),
                            "type": "SCHEDULE_ENDING",
                            "title": notification.get('title'),
                            "content": notification.get('content'),
                            "related_id": notification.get('related_id'),
                            "created_at": notification.get('created_at') or datetime.now().isoformat(),
                            "is_read": notification.get('is_read', False)
                        }
                        
                        await socketio_service.send_notification(str(user_id), notification_payload)
                        logger.info(f"📬 [Socket.IO 브로드캐스트] 성공: notification_id={notification.get('notification_id')}, user_id={user_id}")
                    except Exception as e:
                        logger.warning(f"⚠️ [Socket.IO 브로드캐스트] 실패: notification_id={notification.get('notification_id')}, error={e}")
            else:
                logger.info(f"ℹ️ [스케줄 알림] 브로드캐스트할 알림이 없음: user_id={user_id}")
            
            logger.info(f"✅ [스케줄 알림] 완료: user_id={user_id}, 알림 {len(unique_notifications)}개 브로드캐스트")
            
        except Exception as e:
            logger.error(f"❌ [스케줄 알림] 전체 실패: user_id={user_id}, error={e}")
            import traceback
            logger.error(traceback.format_exc())

