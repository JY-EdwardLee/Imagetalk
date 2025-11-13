"""
알림 관련 비즈니스 로직
"""

from sqlalchemy.orm import Session
from sqlalchemy import desc
from fastapi import HTTPException
from database.orm import Notification, NotificationType
from typing import List, Optional
import logging

logger = logging.getLogger(__name__)


class NotificationService:
    """알림 관련 서비스"""
    
    @staticmethod
    def get_notifications(
        db: Session,
        user_id: int,
        limit: int = 50,
        offset: int = 0,
        is_read: Optional[bool] = None
    ) -> List[Notification]:
        """
        사용자의 알림 목록 조회
        
        Args:
            db: 데이터베이스 세션
            user_id: 사용자 ID
            limit: 조회할 최대 개수 (기본값: 50)
            offset: 건너뛸 개수 (기본값: 0)
            is_read: 읽음 여부 필터 (None이면 전체)
            
        Returns:
            List[Notification]: 알림 목록 (최신순)
        """
        query = db.query(Notification).filter(Notification.user_id == user_id)
        
        # 읽음 여부 필터
        if is_read is not None:
            query = query.filter(Notification.is_read == is_read)
        
        # 최신순 정렬
        notifications = query.order_by(desc(Notification.created_at)).offset(offset).limit(limit).all()
        
        logger.info(f"📋 알림 목록 조회: user_id={user_id}, limit={limit}, offset={offset}, is_read={is_read}, 결과={len(notifications)}개")
        
        return notifications
    
    @staticmethod
    def get_notification_count(db: Session, user_id: int) -> dict:
        """
        사용자의 알림 개수 조회 (전체, 읽지 않음)
        
        Args:
            db: 데이터베이스 세션
            user_id: 사용자 ID
            
        Returns:
            dict: {"total": 전체 개수, "unread": 읽지 않은 개수}
        """
        total_count = db.query(Notification).filter(Notification.user_id == user_id).count()
        unread_count = db.query(Notification).filter(
            Notification.user_id == user_id,
            Notification.is_read == False
        ).count()
        
        logger.info(f"📊 알림 개수 조회: user_id={user_id}, total={total_count}, unread={unread_count}")
        
        return {
            "total": total_count,
            "unread": unread_count
        }
    
    @staticmethod
    def mark_as_read(db: Session, notification_id: int, user_id: int) -> Notification:
        """
        알림을 읽음 처리
        
        Args:
            db: 데이터베이스 세션
            notification_id: 알림 ID
            user_id: 사용자 ID (권한 확인용)
            
        Returns:
            Notification: 업데이트된 알림 객체
            
        Raises:
            HTTPException: 알림을 찾을 수 없거나 권한이 없는 경우
        """
        notification = db.query(Notification).filter(
            Notification.notification_id == notification_id
        ).first()
        
        if not notification:
            logger.warning(f"❌ 알림을 찾을 수 없음: notification_id={notification_id}")
            raise HTTPException(status_code=404, detail="알림을 찾을 수 없습니다")
        
        # 권한 확인 (본인의 알림만 읽음 처리 가능)
        if notification.user_id != user_id:
            logger.warning(f"❌ 알림 읽음 처리 권한 없음: notification_id={notification_id}, user_id={user_id}, owner_id={notification.user_id}")
            raise HTTPException(status_code=403, detail="이 알림을 읽음 처리할 권한이 없습니다")
        
        # 이미 읽음 처리된 경우
        if notification.is_read:
            logger.info(f"ℹ️ 이미 읽음 처리된 알림: notification_id={notification_id}")
            return notification
        
        # 읽음 처리
        notification.is_read = True
        db.commit()
        db.refresh(notification)
        
        logger.info(f"✅ 알림 읽음 처리 완료: notification_id={notification_id}, user_id={user_id}")
        
        return notification
    
    @staticmethod
    def mark_all_as_read(db: Session, user_id: int) -> int:
        """
        사용자의 모든 알림을 읽음 처리
        
        Args:
            db: 데이터베이스 세션
            user_id: 사용자 ID
            
        Returns:
            int: 읽음 처리된 알림 개수
        """
        # 읽지 않은 알림만 조회
        unread_notifications = db.query(Notification).filter(
            Notification.user_id == user_id,
            Notification.is_read == False
        ).all()
        
        count = len(unread_notifications)
        
        if count == 0:
            logger.info(f"ℹ️ 읽지 않은 알림이 없음: user_id={user_id}")
            return 0
        
        # 모든 알림을 읽음 처리
        for notification in unread_notifications:
            notification.is_read = True
        
        db.commit()
        
        logger.info(f"✅ 전체 알림 읽음 처리 완료: user_id={user_id}, count={count}")
        
        return count

