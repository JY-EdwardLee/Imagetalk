"""
친구 관련 비즈니스 로직
"""

from sqlalchemy.orm import Session
from sqlalchemy import or_, and_
from fastapi import HTTPException
from database.orm import User, Friend, FriendStatus
from typing import Optional, List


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
        # 1. 받는 사람 조회
        receiver = FriendService.search_user_by_email(db, receiver_email)
        if not receiver:
            raise HTTPException(status_code=404, detail="해당 이메일의 사용자를 찾을 수 없습니다")
        
        # 2. 자기 자신에게 요청 방지
        if requester_id == receiver.user_id:
            raise HTTPException(status_code=400, detail="자기 자신에게 친구 요청을 보낼 수 없습니다")
        
        # 3. 이미 친구 관계 존재 여부 확인 (양방향)
        existing_friendship = db.query(Friend).filter(
            or_(
                and_(Friend.requester_id == requester_id, Friend.receiver_id == receiver.user_id),
                and_(Friend.requester_id == receiver.user_id, Friend.receiver_id == requester_id)
            )
        ).first()
        
        if existing_friendship:
            raise HTTPException(status_code=400, detail="이미 친구신청 혹은 친구관계입니다")
        
        # 4. 친구 요청 생성
        friend_request = Friend(
            requester_id=requester_id,
            receiver_id=receiver.user_id,
            status=FriendStatus.PENDING
        )
        
        db.add(friend_request)
        db.commit()
        db.refresh(friend_request)
        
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
        # Friend와 User를 JOIN하여 요청자 정보도 함께 조회
        requests = db.query(Friend, User).join(
            User, Friend.requester_id == User.user_id
        ).filter(
            Friend.receiver_id == user_id,
            Friend.status == FriendStatus.PENDING
        ).all()
        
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
        # 1. 친구 요청 조회
        friend_request = db.query(Friend).filter(
            Friend.friend_id == friend_id
        ).first()
        
        if not friend_request:
            raise HTTPException(status_code=404, detail="친구 요청을 찾을 수 없습니다")
        
        # 2. 권한 확인 (요청 받은 사람만 수락 가능)
        if friend_request.receiver_id != user_id:
            raise HTTPException(status_code=403, detail="이 요청을 수락할 권한이 없습니다")
        
        # 3. 이미 수락된 요청인지 확인
        if friend_request.status == FriendStatus.ACCEPTED:
            raise HTTPException(status_code=400, detail="이미 수락된 요청입니다")
        
        # 4. 상태 업데이트
        friend_request.status = FriendStatus.ACCEPTED
        db.commit()
        db.refresh(friend_request)
        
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
        # 1. 친구 요청 조회
        friend_request = db.query(Friend).filter(
            Friend.friend_id == friend_id
        ).first()
        
        if not friend_request:
            raise HTTPException(status_code=404, detail="친구 요청을 찾을 수 없습니다")
        
        # 2. 권한 확인 (요청 받은 사람만 거절 가능)
        if friend_request.receiver_id != user_id:
            raise HTTPException(status_code=403, detail="이 요청을 거절할 권한이 없습니다")
        
        # 3. PENDING 상태인지 확인
        if friend_request.status != FriendStatus.PENDING:
            raise HTTPException(status_code=400, detail="대기 중인 요청만 거절할 수 있습니다")
        
        # 4. 요청 삭제
        db.delete(friend_request)
        db.commit()
    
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

