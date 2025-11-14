"""
친구 관련 비즈니스 로직
"""

from sqlalchemy.orm import Session
from sqlalchemy import or_, and_
from fastapi import HTTPException
from database.orm import User, Friend, FriendStatus, Notification, NotificationType
from typing import Optional, List
from datetime import datetime
import httpx
import os
import logging
from config import settings

logger = logging.getLogger(__name__)


class FriendService:
    """친구 관련 서비스"""
    
    @staticmethod
    def search_user_by_email(db: Session, email: str) -> Optional[User]:
        """
        이메일로 사용자 검색
        
        Args:
            db: 데이터베이스 세션
            email: 검색할 이메일
            
        Returns:
            User: 사용자 객체 (없으면 None)
        """
        user = db.query(User).filter(
            User.email == email,
            User.is_deleted == False
        ).first()
        
        return user
    
    @staticmethod
    def add_friend_request(db: Session, requester_id: int, receiver_email: str) -> Friend:
        """
        친구 추가 요청
        
        Args:
            db: 데이터베이스 세션
            requester_id: 요청 보내는 사용자 ID
            receiver_email: 요청 받는 사용자 이메일
            
        Returns:
            Friend: 생성된 친구 관계 객체
            
        Raises:
            HTTPException: 사용자를 찾을 수 없거나 이미 친구인 경우
        """
        logger.info(f"📤 [친구 요청] 시작: requester_id={requester_id}, receiver_email={receiver_email}")
        
        # 1. 받는 사람 조회
        logger.info(f"🔍 [친구 요청] 1단계: 받는 사람 조회 중...")
        receiver = FriendService.search_user_by_email(db, receiver_email)
        if not receiver:
            logger.warning(f"❌ [친구 요청] 받는 사람을 찾을 수 없음: {receiver_email}")
            raise HTTPException(status_code=404, detail="해당 이메일의 사용자를 찾을 수 없습니다")
        logger.info(f"✅ [친구 요청] 받는 사람 찾음: user_id={receiver.user_id}, name={receiver.name}")
        
        # 2. 자기 자신에게 요청 방지
        if requester_id == receiver.user_id:
            logger.warning(f"❌ [친구 요청] 자기 자신에게 요청 시도: requester_id={requester_id}")
            raise HTTPException(status_code=400, detail="자기 자신에게 친구 요청을 보낼 수 없습니다")
        
        # 3. 이미 친구 관계 존재 여부 확인 (양방향)
        logger.info(f"🔍 [친구 요청] 2단계: 기존 친구 관계 확인 중...")
        existing_friendship = db.query(Friend).filter(
            or_(
                and_(Friend.requester_id == requester_id, Friend.receiver_id == receiver.user_id),
                and_(Friend.requester_id == receiver.user_id, Friend.receiver_id == requester_id)
            )
        ).first()
        
        if existing_friendship:
            logger.warning(f"❌ [친구 요청] 이미 친구 관계 존재: friend_id={existing_friendship.friend_id}, status={existing_friendship.status}")
            raise HTTPException(status_code=400, detail="이미 친구신청 혹은 친구관계입니다")
        logger.info(f"✅ [친구 요청] 기존 친구 관계 없음")
        
        # 4. 친구 요청 생성
        logger.info(f"📝 [친구 요청] 3단계: 친구 요청 DB 저장 중...")
        friend_request = Friend(
            requester_id=requester_id,
            receiver_id=receiver.user_id,
            status=FriendStatus.PENDING
        )
        
        db.add(friend_request)
        db.commit()
        db.refresh(friend_request)
        logger.info(f"✅ [친구 요청] 친구 요청 DB 저장 완료: friend_id={friend_request.friend_id}")
        
        # 5. 알림 생성 (친구 요청 받은 사람에게)
        logger.info(f"📬 [친구 요청] 4단계: 알림 생성 시작...")
        try:
            # 요청 보낸 사람 정보 조회
            requester = db.query(User).filter(User.user_id == requester_id).first()
            requester_name = requester.nickname if requester and requester.nickname else (requester.name if requester else "사용자")
            logger.info(f"👤 [친구 요청] 요청 보낸 사람 정보: name={requester_name}")
            
            notification = Notification(
                user_id=receiver.user_id,
                type=NotificationType.FRIEND_REQUEST,
                title="친구 요청",
                content=f"{requester_name}님이 친구 요청을 보냈습니다.",
                related_id=friend_request.friend_id,
                is_read=False
            )
            
            db.add(notification)
            db.commit()
            db.refresh(notification)
            logger.info(f"✅ [친구 요청] 알림 DB 저장 완료: notification_id={notification.notification_id}")
            
            # 6. Socket.IO로 실시간 알림 전송 (chat-producer API 호출)
            logger.info(f"🔗 [친구 요청] 5단계: Socket.IO 알림 전송 시작...")
            try:
                chat_producer_url = settings.CHAT_PRODUCER_URL or os.getenv("CHAT_PRODUCER_URL") or "http://localhost:8001"
                base_url = chat_producer_url.rstrip('/')
                
                # CHAT_PRODUCER_URL에 이미 /api가 포함되어 있는지 확인
                if base_url.endswith('/api'):
                    # 이미 /api로 끝나면 /chat/notifications/send만 추가
                    notification_url = base_url + "/chat/notifications/send"
                elif base_url.endswith('/api/chat'):
                    # 이미 /api/chat로 끝나면 /notifications/send만 추가
                    notification_url = base_url + "/notifications/send"
                else:
                    # /api가 없으면 /api/chat/notifications/send 추가
                    notification_url = base_url + "/api/chat/notifications/send"
                
                logger.info(f"🌐 [친구 요청] 알림 전송 URL: {notification_url}")
                
                notification_payload = {
                    "user_id": receiver.user_id,
                    "type": NotificationType.FRIEND_REQUEST.value,
                    "title": "친구 요청",
                    "content": f"{requester_name}님이 친구 요청을 보냈습니다.",
                    "related_id": friend_request.friend_id,
                    "notification_id": notification.notification_id
                }
                
                # 동기 HTTP 요청 (타임아웃 5초)
                with httpx.Client(timeout=5.0) as client:
                    response = client.post(notification_url, json=notification_payload)
                    if response.status_code == 200:
                        logger.info(f"✅ [친구 요청] Socket.IO 알림 전송 완료: user_id={receiver.user_id}, notification_id={notification.notification_id}")
                    else:
                        logger.warning(f"⚠️ [친구 요청] Socket.IO 알림 전송 실패: status={response.status_code}, response={response.text}")
            except Exception as socket_error:
                # Socket.IO 전송 실패는 치명적이지 않으므로 로그만 남기고 계속 진행
                logger.warning(f"⚠️ [친구 요청] Socket.IO 알림 전송 실패: {socket_error}")
        except Exception as e:
            # 알림 생성 실패는 치명적이지 않으므로 로그만 남기고 계속 진행
            logger.error(f"❌ [친구 요청] 알림 생성 실패: {e}")
            db.rollback()
        
        logger.info(f"✅ [친구 요청] 완료: friend_id={friend_request.friend_id}")
        return friend_request
    
    @staticmethod
    def get_friend_requests(db: Session, user_id: int) -> List[dict]:
        """
        내가 받은 친구 요청 목록 조회 (PENDING 상태만)
        
        Args:
            db: 데이터베이스 세션
            user_id: 현재 사용자 ID
            
        Returns:
            List[dict]: 친구 요청 목록 (요청자 정보 포함)
        """
        logger.info(f"📋 [친구 요청 목록 조회] 시작: user_id={user_id}")
        
        # Friend와 User를 JOIN하여 요청자 정보도 함께 조회
        requests = db.query(Friend, User).join(
            User, Friend.requester_id == User.user_id
        ).filter(
            Friend.receiver_id == user_id,
            Friend.status == FriendStatus.PENDING
        ).all()
        
        logger.info(f"📋 [친구 요청 목록 조회] DB 조회 결과: {len(requests)}개")
        
        # 디버깅: 모든 PENDING 친구 요청 조회 (receiver_id 무관)
        all_pending = db.query(Friend).filter(
            Friend.status == FriendStatus.PENDING
        ).all()
        logger.info(f"🔍 [친구 요청 목록 조회] 전체 PENDING 친구 요청: {len(all_pending)}개")
        for req in all_pending:
            logger.info(f"   - friend_id={req.friend_id}, requester_id={req.requester_id}, receiver_id={req.receiver_id}, status={req.status}")
        
        # 응답 데이터 구성
        result = []
        for friend, user in requests:
            result.append({
                "friend_id": friend.friend_id,
                "requester_id": user.user_id,
                "requester_name": user.name,
                "requester_nickname": user.nickname,
                "requester_email": user.email,
                "requester_profile_image": user.profile_image,
                "status": friend.status.value,
                "created_at": friend.created_at
            })
        
        return result
    
    @staticmethod
    def accept_friend_request(db: Session, friend_id: int, user_id: int) -> Friend:
        """
        친구 요청 수락
        
        Args:
            db: 데이터베이스 세션
            friend_id: 친구 관계 ID
            user_id: 현재 사용자 ID (요청 받은 사람)
            
        Returns:
            Friend: 업데이트된 친구 관계 객체
            
        Raises:
            HTTPException: 요청을 찾을 수 없거나 권한이 없는 경우
        """
        logger.info(f"✅ [친구 요청 수락] 시작: friend_id={friend_id}, user_id={user_id}")
        
        # 1. 친구 요청 조회
        logger.info(f"🔍 [친구 요청 수락] 1단계: 친구 요청 조회 중...")
        friend_request = db.query(Friend).filter(
            Friend.friend_id == friend_id
        ).first()
        
        if not friend_request:
            logger.warning(f"❌ [친구 요청 수락] 친구 요청을 찾을 수 없음: friend_id={friend_id}")
            raise HTTPException(status_code=404, detail="친구 요청을 찾을 수 없습니다")
        logger.info(f"✅ [친구 요청 수락] 친구 요청 찾음: requester_id={friend_request.requester_id}, receiver_id={friend_request.receiver_id}, status={friend_request.status}")
        
        # 2. 권한 확인 (요청 받은 사람만 수락 가능)
        if friend_request.receiver_id != user_id:
            logger.warning(f"❌ [친구 요청 수락] 권한 없음: receiver_id={friend_request.receiver_id}, user_id={user_id}")
            raise HTTPException(status_code=403, detail="이 요청을 수락할 권한이 없습니다")
        logger.info(f"✅ [친구 요청 수락] 권한 확인 완료")
        
        # 3. 이미 수락된 요청인지 확인
        if friend_request.status == FriendStatus.ACCEPTED:
            logger.warning(f"⚠️ [친구 요청 수락] 이미 수락된 요청: friend_id={friend_id}")
            raise HTTPException(status_code=400, detail="이미 수락된 요청입니다")
        
        # 4. 상태 업데이트
        logger.info(f"📝 [친구 요청 수락] 2단계: 상태 업데이트 중...")
        friend_request.status = FriendStatus.ACCEPTED
        db.commit()
        db.refresh(friend_request)
        logger.info(f"✅ [친구 요청 수락] 상태 업데이트 완료: status=ACCEPTED")
        
        # 4-1. 친구 요청 알림 읽음 처리 (수락한 사람의 알림)
        logger.info(f"📬 [친구 요청 수락] 2-1단계: 친구 요청 알림 읽음 처리 중...")
        try:
            # related_id가 friend_id이고, type이 FRIEND_REQUEST이고, user_id가 receiver_id인 알림 찾기
            friend_request_notification = db.query(Notification).filter(
                Notification.related_id == friend_id,
                Notification.type == NotificationType.FRIEND_REQUEST,
                Notification.user_id == user_id,  # 수락한 사람(receiver)의 알림
                Notification.is_read == False
            ).first()
            
            if friend_request_notification:
                friend_request_notification.is_read = True
                db.commit()
                logger.info(f"✅ [친구 요청 수락] 친구 요청 알림 읽음 처리 완료: notification_id={friend_request_notification.notification_id}")
            else:
                logger.info(f"ℹ️ [친구 요청 수락] 읽지 않은 친구 요청 알림이 없음 (이미 읽음 처리되었거나 없음)")
        except Exception as e:
            # 알림 읽음 처리 실패는 치명적이지 않으므로 로그만 남기고 계속 진행
            logger.warning(f"⚠️ [친구 요청 수락] 친구 요청 알림 읽음 처리 실패: {e}")
        
        # 5. 알림 생성 (친구 요청 보낸 사람에게)
        logger.info(f"📬 [친구 요청 수락] 3단계: 알림 생성 시작...")
        try:
            # 요청 받은 사람(수락한 사람) 정보 조회
            accepter = db.query(User).filter(User.user_id == user_id).first()
            accepter_name = accepter.nickname if accepter and accepter.nickname else (accepter.name if accepter else "사용자")
            logger.info(f"👤 [친구 요청 수락] 수락한 사람 정보: name={accepter_name}")
            
            notification = Notification(
                user_id=friend_request.requester_id,
                type=NotificationType.FRIEND_REQUEST_ACCEPTED,
                title="친구 요청 수락",
                content=f"{accepter_name}님이 친구 요청을 수락했습니다.",
                related_id=friend_request.friend_id,
                is_read=False
            )
            
            db.add(notification)
            db.commit()
            db.refresh(notification)
            logger.info(f"✅ [친구 요청 수락] 알림 DB 저장 완료: notification_id={notification.notification_id}, requester_id={friend_request.requester_id}")
            
            # 6. Socket.IO로 실시간 알림 전송 (chat-producer API 호출)
            logger.info(f"🔗 [친구 요청 수락] 4단계: Socket.IO 알림 전송 시작...")
            try:
                chat_producer_url = settings.CHAT_PRODUCER_URL or os.getenv("CHAT_PRODUCER_URL") or "http://localhost:8001"
                base_url = chat_producer_url.rstrip('/')
                
                # CHAT_PRODUCER_URL에 이미 /api가 포함되어 있는지 확인
                if base_url.endswith('/api'):
                    # 이미 /api로 끝나면 /chat/notifications/send만 추가
                    notification_url = base_url + "/chat/notifications/send"
                elif base_url.endswith('/api/chat'):
                    # 이미 /api/chat로 끝나면 /notifications/send만 추가
                    notification_url = base_url + "/notifications/send"
                else:
                    # /api가 없으면 /api/chat/notifications/send 추가
                    notification_url = base_url + "/api/chat/notifications/send"
                
                logger.info(f"🌐 [친구 요청 수락] 알림 전송 URL: {notification_url}")
                
                notification_payload = {
                    "user_id": friend_request.requester_id,
                    "type": NotificationType.FRIEND_REQUEST_ACCEPTED.value,
                    "title": "친구 요청 수락",
                    "content": f"{accepter_name}님이 친구 요청을 수락했습니다.",
                    "related_id": friend_request.friend_id,
                    "notification_id": notification.notification_id
                }
                
                # 동기 HTTP 요청 (타임아웃 5초)
                with httpx.Client(timeout=5.0) as client:
                    response = client.post(notification_url, json=notification_payload)
                    if response.status_code == 200:
                        logger.info(f"✅ [친구 요청 수락] Socket.IO 알림 전송 완료: user_id={friend_request.requester_id}, notification_id={notification.notification_id}")
                    else:
                        logger.warning(f"⚠️ [친구 요청 수락] Socket.IO 알림 전송 실패: status={response.status_code}, response={response.text}")
            except Exception as socket_error:
                # Socket.IO 전송 실패는 치명적이지 않으므로 로그만 남기고 계속 진행
                logger.warning(f"⚠️ [친구 요청 수락] Socket.IO 알림 전송 실패: {socket_error}")
        except Exception as e:
            # 알림 생성 실패는 치명적이지 않으므로 로그만 남기고 계속 진행
            logger.error(f"❌ [친구 요청 수락] 알림 생성 실패: {e}")
            db.rollback()
        
        logger.info(f"✅ [친구 요청 수락] 완료: friend_id={friend_request.friend_id}")
        return friend_request
    
    @staticmethod
    def reject_friend_request(db: Session, friend_id: int, user_id: int) -> None:
        """
        친구 요청 거절 (요청 삭제)
        
        Args:
            db: 데이터베이스 세션
            friend_id: 친구 관계 ID
            user_id: 현재 사용자 ID (요청 받은 사람)
            
        Raises:
            HTTPException: 요청을 찾을 수 없거나 권한이 없는 경우
        """
        logger.info(f"❌ [친구 요청 거절] 시작: friend_id={friend_id}, user_id={user_id}")
        
        # 1. 친구 요청 조회
        logger.info(f"🔍 [친구 요청 거절] 1단계: 친구 요청 조회 중...")
        friend_request = db.query(Friend).filter(
            Friend.friend_id == friend_id
        ).first()
        
        if not friend_request:
            logger.warning(f"❌ [친구 요청 거절] 친구 요청을 찾을 수 없음: friend_id={friend_id}")
            raise HTTPException(status_code=404, detail="친구 요청을 찾을 수 없습니다")
        logger.info(f"✅ [친구 요청 거절] 친구 요청 찾음: requester_id={friend_request.requester_id}, receiver_id={friend_request.receiver_id}, status={friend_request.status}")
        
        # 2. 권한 확인 (요청 받은 사람만 거절 가능)
        if friend_request.receiver_id != user_id:
            logger.warning(f"❌ [친구 요청 거절] 권한 없음: receiver_id={friend_request.receiver_id}, user_id={user_id}")
            raise HTTPException(status_code=403, detail="이 요청을 거절할 권한이 없습니다")
        logger.info(f"✅ [친구 요청 거절] 권한 확인 완료")
        
        # 3. PENDING 상태인지 확인
        if friend_request.status != FriendStatus.PENDING:
            logger.warning(f"⚠️ [친구 요청 거절] PENDING 상태가 아님: status={friend_request.status}")
            raise HTTPException(status_code=400, detail="대기 중인 요청만 거절할 수 있습니다")
        
        # 3-1. 친구 요청 알림 읽음 처리 (거절한 사람의 알림)
        logger.info(f"📬 [친구 요청 거절] 2단계: 친구 요청 알림 읽음 처리 중...")
        try:
            # related_id가 friend_id이고, type이 FRIEND_REQUEST이고, user_id가 receiver_id인 알림 찾기
            friend_request_notification = db.query(Notification).filter(
                Notification.related_id == friend_id,
                Notification.type == NotificationType.FRIEND_REQUEST,
                Notification.user_id == user_id,  # 거절한 사람(receiver)의 알림
                Notification.is_read == False
            ).first()
            
            if friend_request_notification:
                friend_request_notification.is_read = True
                db.commit()
                logger.info(f"✅ [친구 요청 거절] 친구 요청 알림 읽음 처리 완료: notification_id={friend_request_notification.notification_id}")
            else:
                logger.info(f"ℹ️ [친구 요청 거절] 읽지 않은 친구 요청 알림이 없음 (이미 읽음 처리되었거나 없음)")
        except Exception as e:
            # 알림 읽음 처리 실패는 치명적이지 않으므로 로그만 남기고 계속 진행
            logger.warning(f"⚠️ [친구 요청 거절] 친구 요청 알림 읽음 처리 실패: {e}")
        
        # 4. 요청 삭제
        logger.info(f"🗑️ [친구 요청 거절] 3단계: 친구 요청 삭제 중...")
        db.delete(friend_request)
        db.commit()
        logger.info(f"✅ [친구 요청 거절] 완료: friend_id={friend_id}")
    
    @staticmethod
    def cancel_friend_request(db: Session, friend_id: int, user_id: int) -> None:
        """
        친구 요청 취소 (요청 삭제)
        
        Args:
            db: 데이터베이스 세션
            friend_id: 친구 관계 ID
            user_id: 현재 사용자 ID (요청 보낸 사람)
            
        Raises:
            HTTPException: 요청을 찾을 수 없거나 권한이 없는 경우
        """
        # 1. 친구 요청 조회
        friend_request = db.query(Friend).filter(
            Friend.friend_id == friend_id
        ).first()
        
        if not friend_request:
            raise HTTPException(status_code=404, detail="친구 요청을 찾을 수 없습니다")
        
        # 2. 권한 확인 (요청 보낸 사람만 취소 가능)
        if friend_request.requester_id != user_id:
            raise HTTPException(status_code=403, detail="이 요청을 취소할 권한이 없습니다")
        
        # 3. PENDING 상태인지 확인
        if friend_request.status != FriendStatus.PENDING:
            raise HTTPException(status_code=400, detail="대기 중인 요청만 취소할 수 있습니다")
        
        # 4. 요청 삭제
        db.delete(friend_request)
        db.commit()
    
    @staticmethod
    def get_friend_list(db: Session, user_id: int) -> List[dict]:
        """
        친구 목록 조회 (ACCEPTED 상태만)
        
        Args:
            db: 데이터베이스 세션
            user_id: 현재 사용자 ID
            
        Returns:
            List[dict]: 친구 목록 (친구의 정보 포함)
        """
        # 내가 requester이거나 receiver인 ACCEPTED 상태의 친구 관계 조회
        # Case 1: 내가 요청을 보낸 경우 (requester_id = user_id)
        friends_as_requester = db.query(Friend, User).join(
            User, Friend.receiver_id == User.user_id
        ).filter(
            Friend.requester_id == user_id,
            Friend.status == FriendStatus.ACCEPTED
        ).all()
        
        # Case 2: 내가 요청을 받은 경우 (receiver_id = user_id)
        friends_as_receiver = db.query(Friend, User).join(
            User, Friend.requester_id == User.user_id
        ).filter(
            Friend.receiver_id == user_id,
            Friend.status == FriendStatus.ACCEPTED
        ).all()
        
        # 결과 병합
        result = []
        
        for friend, user in friends_as_requester:
            result.append({
                "friend_id": friend.friend_id,
                "user_id": user.user_id,
                "name": user.name,
                "nickname": user.nickname,
                "email": user.email,
                "profile_image": user.profile_image,
                "created_at": friend.created_at
            })
        
        for friend, user in friends_as_receiver:
            result.append({
                "friend_id": friend.friend_id,
                "user_id": user.user_id,
                "name": user.name,
                "nickname": user.nickname,
                "email": user.email,
                "profile_image": user.profile_image,
                "created_at": friend.created_at
            })
        
        return result
    
    @staticmethod
    def delete_friend(db: Session, friend_id: int, user_id: int) -> None:
        """
        친구 삭제 (friends 행 삭제)
        
        Args:
            db: 데이터베이스 세션
            friend_id: 친구 관계 ID
            user_id: 현재 사용자 ID
            
        Raises:
            HTTPException: 친구 관계를 찾을 수 없거나 권한이 없는 경우
        """
        # 1. 친구 관계 조회
        friendship = db.query(Friend).filter(
            Friend.friend_id == friend_id
        ).first()
        
        if not friendship:
            raise HTTPException(status_code=404, detail="친구 관계를 찾을 수 없습니다")
        
        # 2. 권한 확인 (자신이 포함된 관계만 삭제 가능)
        if friendship.requester_id != user_id and friendship.receiver_id != user_id:
            raise HTTPException(status_code=403, detail="이 친구 관계를 삭제할 권한이 없습니다")
        
        # 3. 삭제
        db.delete(friendship)
        db.commit()

