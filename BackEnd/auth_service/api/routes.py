from fastapi import APIRouter, HTTPException, Depends
from typing import Dict

router = APIRouter()


@router.post("/login")
async def login(login_data: Dict):
    """일반 로그인"""
    # TODO: 로그인 로직 구현
    return {"message": "로그인 성공"}


@router.post("/register")
async def register(register_data: Dict):
    """회원가입"""
    # TODO: 회원가입 로직 구현
    return {"message": "회원가입 성공"}


@router.post("/logout")
async def logout():
    """로그아웃"""
    # TODO: 로그아웃 로직 구현
    return {"message": "로그아웃 성공"}


@router.get("/google")
async def google_login():
    """Google 소셜 로그인 (동기 처리)"""
    # TODO: Google OAuth 로그인 URL 리다이렉트
    return {"message": "Google 로그인"}


@router.get("/callback/google")
async def google_callback(code: str):
    """Google 소셜 로그인 콜백 (동기 처리)"""
    # TODO: Google OAuth 토큰 교환 및 사용자 정보 가져오기
    return {"message": "Google 로그인 콜백"}


@router.get("/kakao")
async def kakao_login():
    """Kakao 소셜 로그인 (동기 처리)"""
    # TODO: Kakao OAuth 로그인 URL 리다이렉트
    return {"message": "Kakao 로그인"}


@router.get("/callback/kakao")
async def kakao_callback(code: str):
    """Kakao 소셜 로그인 콜백 (동기 처리)"""
    # TODO: Kakao OAuth 토큰 교환 및 사용자 정보 가져오기
    return {"message": "Kakao 로그인 콜백"}


@router.get("/naver")
async def naver_login():
    """Naver 소셜 로그인 (동기 처리)"""
    # TODO: Naver OAuth 로그인 URL 리다이렉트
    return {"message": "Naver 로그인"}


@router.get("/callback/naver")
async def naver_callback(code: str):
    """Naver 소셜 로그인 콜백 (동기 처리)"""
    # TODO: Naver OAuth 토큰 교환 및 사용자 정보 가져오기
    return {"message": "Naver 로그인 콜백"}


@router.post("/token/refresh")
async def refresh_token(refresh_token: str):
    """토큰 갱신"""
    # TODO: 리프레시 토큰으로 액세스 토큰 갱신
    return {"message": "토큰 갱신 성공"}


@router.get("/me")
async def get_current_user():
    """현재 로그인한 사용자 정보 조회"""
    # TODO: JWT 토큰으로 사용자 정보 조회
    return {"message": "사용자 정보"}


@router.post("/friend/request")
async def send_friend_request(friend_id: str):
    """친구 추가 요청 (Kafka 사용)"""
    # TODO: Kafka로 친구 추가 요청 메시지 발행
    # from message.producer import send_friend_request_event
    # await send_friend_request_event(user_id, friend_id)
    return {"message": "친구 추가 요청 전송"}

