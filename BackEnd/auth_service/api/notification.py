"""
알림 관련 API 엔드포인트
"""

from fastapi import APIRouter, Depends, HTTPException, Request, Query
from sqlalchemy.orm import Session
from database import get_db
from schema import (
    NotificationResponse,
    NotificationListResponse,
    MessageResponse
)
from service.notification_service import NotificationService
from security import verify_token
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


def get_current_user_id(request: Request) -> int:
    """
    쿠키에서 JWT 토큰을 추출하여 user_id 반환
    
    Args:
        request: FastAPI Request 객체
        
    Returns:
        int: 현재 사용자의 user_id
        
    Raises:
        HTTPException: 토큰이 없거나 유효하지 않은 경우
    """
    access_token = request.cookies.get("access_token")
    if not access_token:
        raise HTTPException(status_code=401, detail="인증이 필요합니다")
    
    payload = verify_token(access_token)
    if not payload or "user_id" not in payload:
        raise HTTPException(status_code=401, detail="유효하지 않은 토큰입니다")
    
    return payload["user_id"]


@router.get("", response_model=NotificationListResponse)
async def get_notifications(
    limit: int = Query(50, ge=1, le=100, description="조회할 최대 개수"),
    offset: int = Query(0, ge=0, description="건너뛸 개수"),
    is_read: bool = Query(None, description="읽음 여부 필터 (None이면 전체)"),
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id)
):
    """
    내 알림 목록 조회
    
    - 최신순으로 정렬
    - 읽음 여부로 필터링 가능
    - 전체 개수와 읽지 않은 개수 포함
    """
    # 알림 목록 조회
    notifications = NotificationService.get_notifications(
        db=db,
        user_id=current_user_id,
        limit=limit,
        offset=offset,
        is_read=is_read
    )
    
    # 전체 개수 조회
    counts = NotificationService.get_notification_count(db=db, user_id=current_user_id)
    
    return NotificationListResponse(
        notifications=[
            NotificationResponse(
                notification_id=notif.notification_id,
                user_id=notif.user_id,
                type=notif.type.value if notif.type else None,
                title=notif.title,
                content=notif.content,
                related_id=notif.related_id,
                is_read=notif.is_read,
                created_at=notif.created_at
            )
            for notif in notifications
        ],
        total_count=counts["total"],
        unread_count=counts["unread"]
    )


@router.patch("/{notification_id}/read", response_model=NotificationResponse)
async def mark_notification_as_read(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id)
):
    """
    알림을 읽음 처리
    
    - 본인의 알림만 읽음 처리 가능
    """
    notification = NotificationService.mark_as_read(
        db=db,
        notification_id=notification_id,
        user_id=current_user_id
    )
    
    return NotificationResponse(
        notification_id=notification.notification_id,
        user_id=notification.user_id,
        type=notification.type.value if notification.type else None,
        title=notification.title,
        content=notification.content,
        related_id=notification.related_id,
        is_read=notification.is_read,
        created_at=notification.created_at
    )


@router.patch("/read-all", response_model=MessageResponse)
async def mark_all_notifications_as_read(
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id)
):
    """
    내 모든 알림을 읽음 처리
    
    - 읽지 않은 알림만 읽음 처리
    - 읽음 처리된 알림 개수 반환
    """
    count = NotificationService.mark_all_as_read(
        db=db,
        user_id=current_user_id
    )
    
    return MessageResponse(
        message=f"{count}개의 알림을 읽음 처리했습니다"
    )


@router.post("", response_model=NotificationResponse)
async def create_notification(
    notification_data: dict,
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id)
):
    """
    알림 생성 (chat-producer에서 호출)
    
    - chat-producer에서 스케줄 알림을 생성할 때 사용
    - DB에 알림 저장
    """
    from database.orm import Notification, NotificationType
    
    logger.info(f"📝 [API] 알림 생성 요청: user_id={current_user_id}, type={notification_data.get('type')}")
    
    try:
        notification_type = notification_data.get('type')
        title = notification_data.get('title')
        content = notification_data.get('content')
        related_id = notification_data.get('related_id')
        
        if not notification_type or not title:
            raise HTTPException(status_code=400, detail="type과 title은 필수입니다")
        
        # NotificationType enum 변환
        try:
            notif_type = NotificationType(notification_type)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"유효하지 않은 알림 타입: {notification_type}")
        
        # 알림 생성
        notification = Notification(
            user_id=current_user_id,
            type=notif_type,
            title=title,
            content=content,
            related_id=related_id,
            is_read=False
        )
        
        db.add(notification)
        db.commit()
        db.refresh(notification)
        
        logger.info(f"✅ [API] 알림 생성 완료: notification_id={notification.notification_id}, user_id={current_user_id}")
        
        return NotificationResponse(
            notification_id=notification.notification_id,
            user_id=notification.user_id,
            type=notification.type.value if notification.type else None,
            title=notification.title,
            content=notification.content,
            related_id=notification.related_id,
            is_read=notification.is_read,
            created_at=notification.created_at
        )
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"❌ [API] 알림 생성 실패: user_id={current_user_id}, error={e}")
        raise HTTPException(status_code=500, detail=f"알림 생성 실패: {str(e)}")

