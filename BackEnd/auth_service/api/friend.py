"""
친구 관련 API 엔드포인트
"""

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from database import get_db, Friend, FriendStatus
from schema import (
    SearchUserByEmailRequest, 
    AddFriendRequest, 
    AcceptFriendRequest,
    RejectFriendRequest,
    CancelFriendRequest,
    SearchUserResponse,
    FriendRequestResponse,
    FriendRequestListResponse,
    FriendResponse,
    FriendListResponse,
    MessageResponse
)
from service.friend_service import FriendService
from security import verify_token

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


@router.post("/search", response_model=SearchUserResponse)
async def search_user_by_email(
    search_data: SearchUserByEmailRequest,
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id)
):
    """
    이메일로 사용자 검색
    
    - DB에 해당 이메일이 존재하면 사용자 정보 반환
    - 존재하지 않으면 404 에러
    """
    user = FriendService.search_user_by_email(db, search_data.email)
    
    if not user:
        raise HTTPException(status_code=404, detail="해당 이메일의 사용자를 찾을 수 없습니다")
    
    return SearchUserResponse(
        user_id=user.user_id,
        email=user.email,
        name=user.name,
        nickname=user.nickname,
        profile_image=user.profile_image
    )


@router.post("/request", response_model=MessageResponse)
async def add_friend(
    friend_data: AddFriendRequest,
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id)
):
    """
    친구 추가 요청
    
    - status = 'PENDING'으로 friends 테이블에 행 생성
    - 이미 친구이거나 요청이 존재하면 400 에러
    """
    friend_request = FriendService.add_friend_request(
        db, 
        requester_id=current_user_id,
        receiver_email=friend_data.receiver_email
    )
    
    return MessageResponse(message="친구 요청을 보냈습니다")


@router.get("/requests", response_model=FriendRequestListResponse)
async def get_friend_requests(
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id)
):
    """
    내가 받은 친구 요청 목록 조회
    
    - PENDING 상태인 요청만 반환
    - 요청자의 정보(이름, 이메일, 프로필 이미지 등) 포함
    """
    import logging
    logger = logging.getLogger(__name__)
    logger.info(f"📋 [API] 친구 요청 목록 조회: current_user_id={current_user_id}")
    
    requests = FriendService.get_friend_requests(db, current_user_id)
    
    logger.info(f"📋 [API] 친구 요청 목록 조회 결과: {len(requests)}개")
    
    return FriendRequestListResponse(
        requests=[FriendRequestResponse(**req) for req in requests]
    )


@router.post("/accept", response_model=MessageResponse)
async def accept_friend_request(
    accept_data: AcceptFriendRequest,
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id)
):
    """
    친구 요청 수락
    
    - status를 'ACCEPTED'로 변경
    - 본인이 받은 요청만 수락 가능
    """
    friend_request = FriendService.accept_friend_request(
        db,
        friend_id=accept_data.friend_id,
        user_id=current_user_id
    )
    
    return MessageResponse(message="친구 요청을 수락했습니다")


@router.post("/reject", response_model=MessageResponse)
async def reject_friend_request(
    reject_data: RejectFriendRequest,
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id)
):
    """
    친구 요청 거절
    
    - PENDING 상태의 요청을 삭제
    - 본인이 받은 요청만 거절 가능
    """
    FriendService.reject_friend_request(
        db,
        friend_id=reject_data.friend_id,
        user_id=current_user_id
    )
    
    return MessageResponse(message="친구 요청을 거절했습니다")


@router.post("/cancel", response_model=MessageResponse)
async def cancel_friend_request(
    cancel_data: CancelFriendRequest,
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id)
):
    """
    친구 요청 취소
    
    - PENDING 상태의 요청을 삭제
    - 본인이 보낸 요청만 취소 가능
    """
    FriendService.cancel_friend_request(
        db,
        friend_id=cancel_data.friend_id,
        user_id=current_user_id
    )
    
    return MessageResponse(message="친구 요청을 취소했습니다")


@router.get("/list", response_model=FriendListResponse)
async def get_friend_list(
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id)
):
    """
    친구 목록 조회
    
    - status = 'ACCEPTED' 상태의 친구만 반환
    - 양방향 관계 모두 조회 (내가 요청한 것 + 상대가 요청한 것)
    """
    friends = FriendService.get_friend_list(db, current_user_id)
    
    return FriendListResponse(
        friends=[FriendResponse(**friend) for friend in friends]
    )


@router.delete("/{friend_id}", response_model=MessageResponse)
async def delete_friend(
    friend_id: int,
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id)
):
    """
    친구 삭제
    
    - friends 테이블의 해당 행을 삭제
    - 자신이 포함된 친구 관계만 삭제 가능
    """
    FriendService.delete_friend(
        db,
        friend_id=friend_id,
        user_id=current_user_id
    )
    
    return MessageResponse(message="친구를 삭제했습니다")

