"""
인증 API 엔드포인트
"""

from fastapi import APIRouter, Depends, Response, Request, HTTPException, UploadFile, File, Header
from sqlalchemy.orm import Session
from database import get_db, UserTokenRepository, UserRepository, User

from schema import LoginRequest, GoogleCallbackRequest, KakaoCallbackRequest, NaverCallbackRequest, LoginResponse, UserResponse, TokenRefreshResponse, SetupEmailRequest, SetupEmailResponse, UpdateUserRequest, VerifyTokenRequest, VerifyTokenResponse
from service import AuthService
from service.google_oauth_service import GoogleOAuthService
from service.kafka_service import send_kafka_message
from service.kakao_oauth_service import KakaoOAuthService
from service.naver_oauth_service import NaverOAuthService
from service.user_service import UserService
from security import create_access_token, create_refresh_token, get_refresh_token_expiration, verify_token
from dependencies import get_current_user
from uuid import uuid4
from pathlib import Path

from urllib.parse import urlparse
import os
# 두 가지 실행 환경을 모두 지원하는 조건부 import
try:
    # auth_service 폴더에서 직접 실행할 때
    from config import settings
except ImportError:
    # BackEnd 폴더에서 alembic 등으로 실행할 때
    from auth_service.config import settings

router = APIRouter()


@router.get("/health")
async def health_check():
    """
    Auth Service 헬스 체크
    """
    return {"status": "healthy", "service": "auth"}

# Test login
@router.post("/login", response_model=LoginResponse)
async def login(
    login_data: LoginRequest,
    response: Response,
    db: Session = Depends(get_db)
):
    """
    Test Login (HttpOnly Cookie)
    
    1. DB에서 사용자 조회 (email)
    2. 존재하면 Access Token 발급 (user_id 포함)
    3. HttpOnly Cookie에 JWT 저장
    4. User 객체만 반환
    
    * 비밀번호 검증 없이 이메일만으로 로그인 (테스트용)
    """
    # Service Layer에서 로그인 처리
    access_token, user = AuthService.login(login_data.email, db)
    
    # Refresh Token 생성 및 DB 저장 (기존 토큰 자동 삭제)
    refresh_token = create_refresh_token(user.user_id)
    UserTokenRepository.create_or_update(
        db=db,
        user_id=user.user_id,
        refresh_token=refresh_token,
        expired_at=get_refresh_token_expiration()
    )
    
    email_login_secure = (
        settings.EMAIL_LOGIN_COOKIE_SECURE
        if settings.EMAIL_LOGIN_COOKIE_SECURE is not None
        else not settings.DEBUG
    )
    email_login_samesite = settings.EMAIL_LOGIN_COOKIE_SAMESITE or "lax"

    # HttpOnly Cookie에 Access Token 저장
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,           # JavaScript 접근 차단 (XSS 방어)
        secure=email_login_secure,  # 환경에 따른 HTTPS 전송 제한
        samesite=email_login_samesite,          # CSRF 방어
        max_age=86400,           # 24시간 (초 단위)
        path="/"                 # 모든 경로에서 사용
    )
    
    # HttpOnly Cookie에 Refresh Token 저장
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=email_login_secure,
        samesite=email_login_samesite,
        max_age=604800,          # 7일 (초 단위)
        path="/"
    )
    
    # 응답 (사용자 정보만)
    return LoginResponse(
        user=UserResponse(
            user_id=user.user_id,
            email=user.email,
            name=user.name,
            nickname=user.nickname,
            language=user.language,
            profile_image=user.profile_image,
            social_provider=user.social_provider.value
        )
    )

# code -> 백은드로 받아와서, access token 발급 -> 사용자 정보 추출.
@router.post("/google/token", response_model=LoginResponse)
async def google_token(
    callback_data: GoogleCallbackRequest,
    response: Response,
    db: Session = Depends(get_db)
):
    """
    Google OAuth 토큰 처리 (HttpOnly Cookie)
    
    Flow:
    1. Authorization code를 Google Access Token으로 교환
    2. Access Token으로 Google에서 사용자 정보 조회
    3. DB에서 사용자 조회 또는 생성
    4. JWT Access Token 발급
    5. HttpOnly Cookie에 JWT 저장
    6. 사용자 정보만 반환
    """
    # 1. Google OAuth 처리 (code → user info)
    google_user_info = GoogleOAuthService.process_oauth_callback(callback_data.code)
    
    # 2. 사용자 조회 또는 생성
    user, is_new_user = UserService.get_or_create_google_user(db, google_user_info)
    
    # 3. JWT Access Token 발급
    access_token = create_access_token(
        data={"user_id": user.user_id},
        expires_hours=24
    )
    
    # 4. Refresh Token 생성 및 DB 저장 (기존 토큰 자동 삭제)
    refresh_token = create_refresh_token(user.user_id)
    UserTokenRepository.create_or_update(
        db=db,
        user_id=user.user_id,
        refresh_token=refresh_token,
        expired_at=get_refresh_token_expiration()
    )
    
    # 5. HttpOnly Cookie에 Access Token 저장
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,           # JavaScript 접근 차단 (XSS 방어)
        secure=not settings.DEBUG,  # HTTPS에서만 전송 (production)
        samesite="lax",          # CSRF 방어
        max_age=86400,           # 24시간 (초 단위)
        path="/"                 # 모든 경로에서 사용
    )
    
    # 6. HttpOnly Cookie에 Refresh Token 저장
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=not settings.DEBUG,
        samesite="lax",
        max_age=604800,          # 7일 (초 단위)
        path="/"
    )
    
    # 7. 응답 (사용자 정보 + 신규 회원 여부)
    return LoginResponse(
        user=UserResponse(
            user_id=user.user_id,
            email=user.email,
            name=user.name,
            nickname=user.nickname,
            language=user.language,
            profile_image=user.profile_image,
            social_provider=user.social_provider.value
        ),
        is_new_user=is_new_user
    )


@router.post("/kakao/token", response_model=LoginResponse)
async def kakao_token(
    callback_data: KakaoCallbackRequest,
    response: Response,
    db: Session = Depends(get_db)
):
    """
    Kakao OAuth 토큰 처리 (HttpOnly Cookie)
    
    Flow:
    1. Authorization code를 Kakao Access Token으로 교환
    2. Access Token으로 Kakao에서 사용자 정보 조회
    3. DB에서 사용자 조회 또는 생성
    4. JWT Access Token 발급
    5. HttpOnly Cookie에 JWT 저장
    6. 사용자 정보만 반환
    """
    # 1. Kakao OAuth 처리 (code → user info)
    kakao_user_info = KakaoOAuthService.process_oauth_callback(callback_data.code)
    
    # 2. 사용자 조회 또는 생성
    user, is_new_user = UserService.get_or_create_kakao_user(db, kakao_user_info)
    
    # 3. JWT Access Token 발급
    access_token = create_access_token(
        data={"user_id": user.user_id},
        expires_hours=24
    )
    
    # 4. Refresh Token 생성 및 DB 저장 (기존 토큰 자동 삭제)
    refresh_token = create_refresh_token(user.user_id)
    UserTokenRepository.create_or_update(
        db=db,
        user_id=user.user_id,
        refresh_token=refresh_token,
        expired_at=get_refresh_token_expiration()
    )
    
    # 5. HttpOnly Cookie에 Access Token 저장
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,           # JavaScript 접근 차단 (XSS 방어)
        secure=not settings.DEBUG,  # HTTPS에서만 전송 (production)
        samesite="lax",          # CSRF 방어
        max_age=86400,           # 24시간 (초 단위)
        path="/"                 # 모든 경로에서 사용
    )
    
    # 6. HttpOnly Cookie에 Refresh Token 저장
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=not settings.DEBUG,
        samesite="lax",
        max_age=604800,          # 7일 (초 단위)
        path="/"
    )
    
    # 7. 응답 (사용자 정보 + 신규 회원 여부)
    return LoginResponse(
        user=UserResponse(
            user_id=user.user_id,
            email=user.email,
            name=user.name,
            nickname=user.nickname,
            language=user.language,
            profile_image=user.profile_image,
            social_provider=user.social_provider.value
        ),
        is_new_user=is_new_user
    )


@router.post("/naver/token", response_model=LoginResponse)
async def naver_token(
    callback_data: NaverCallbackRequest,
    response: Response,
    db: Session = Depends(get_db)
):
    """
    Naver OAuth 토큰 처리 (HttpOnly Cookie)
    
    Flow:
    1. Authorization code를 Naver Access Token으로 교환
    2. Access Token으로 Naver에서 사용자 정보 조회
    3. DB에서 사용자 조회 또는 생성
    4. JWT Access Token 발급
    5. HttpOnly Cookie에 JWT 저장
    6. 사용자 정보만 반환
    """
    # 1. Naver OAuth 처리 (code + state → user info)
    naver_user_info = NaverOAuthService.process_oauth_callback(
        callback_data.code,
        callback_data.state
    )
    
    # 2. 사용자 조회 또는 생성
    user, is_new_user = UserService.get_or_create_naver_user(db, naver_user_info)
    
    # 3. JWT Access Token 발급
    access_token = create_access_token(
        data={"user_id": user.user_id},
        expires_hours=24
    )
    
    # 4. Refresh Token 생성 및 DB 저장 (기존 토큰 자동 삭제)
    refresh_token = create_refresh_token(user.user_id)
    UserTokenRepository.create_or_update(
        db=db,
        user_id=user.user_id,
        refresh_token=refresh_token,
        expired_at=get_refresh_token_expiration()
    )
    
    # 5. HttpOnly Cookie에 Access Token 저장
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,           # JavaScript 접근 차단 (XSS 방어)
        secure=not settings.DEBUG,  # HTTPS에서만 전송 (production)
        samesite="lax",          # CSRF 방어
        max_age=86400,           # 24시간 (초 단위)
        path="/"                 # 모든 경로에서 사용
    )
    
    # 6. HttpOnly Cookie에 Refresh Token 저장
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=not settings.DEBUG,
        samesite="lax",
        max_age=604800,          # 7일 (초 단위)
        path="/"
    )
    
    # 7. 응답 (사용자 정보 + 신규 회원 여부)
    return LoginResponse(
        user=UserResponse(
            user_id=user.user_id,
            email=user.email,
            name=user.name,
            nickname=user.nickname,
            language=user.language,
            profile_image=user.profile_image,
            social_provider=user.social_provider.value
        ),
        is_new_user=is_new_user
    )


@router.post("/refresh", response_model=TokenRefreshResponse)
async def refresh_token(
    request: Request,
    response: Response,
    db: Session = Depends(get_db)
):
    """
    Access Token 갱신
    
    Flow:
    1. Cookie에서 Refresh Token 추출
    2. DB에서 Refresh Token 검증
    3. 새로운 Access Token 발급
    4. HttpOnly Cookie에 새 Access Token 저장
    """
    # 1. Cookie에서 Refresh Token 추출
    refresh_token = request.cookies.get("refresh_token")
    
    if not refresh_token:
        raise HTTPException(
            status_code=401,
            detail="Refresh Token이 없습니다."
        )
    
    # 2. DB에서 Refresh Token 검증
    user_token = UserTokenRepository.get_by_token(db, refresh_token)
    
    if not user_token:
        raise HTTPException(
            status_code=401,
            detail="유효하지 않거나 만료된 Refresh Token입니다."
        )
    
    # 3. 새로운 Access Token 발급
    new_access_token = create_access_token(
        data={"user_id": user_token.user_id},
        expires_hours=24
    )
    
    # 이메일 로그인과 동일한 쿠키 설정 사용
    refresh_secure = (
        settings.EMAIL_LOGIN_COOKIE_SECURE
        if settings.EMAIL_LOGIN_COOKIE_SECURE is not None
        else not settings.DEBUG
    )
    refresh_samesite = settings.EMAIL_LOGIN_COOKIE_SAMESITE or "lax"

    # 4. HttpOnly Cookie에 새 Access Token 저장
    response.set_cookie(
        key="access_token",
        value=new_access_token,
        httponly=True,
        secure=refresh_secure,
        samesite=refresh_samesite,
        max_age=86400,  # 24시간
        path="/"
    )
    
    return TokenRefreshResponse(message="토큰 갱신 성공")


@router.get("/verify")
async def verify_access_token(
        response: Response,
        current_user: User = Depends(get_current_user),
        x_original_uri: str = Header(...),
):
    user_id = current_user.user_id

    # parsed = urlparse(x_original_uri)
    # path_parts = parsed.path.strip("/").split("/")

    # if path_parts[:3] == ["api", "query", "users"]:
    #     uri_user_id = path_parts[3]
    #     if uri_user_id != user_id:
    #         raise HTTPException(status_code=403, detail="Access Denied For This User")

    response.status_code = 204
    response.headers["User-Id"] = str(user_id)
    return

    """
    Access Token 검증 (Cookie/Header 자동)
    
    Flow:
    1. Cookie 또는 Authorization Header에서 Access Token 추출
    2. JWT 토큰 검증 (get_current_user dependency에서 자동 처리)
    3. 유효한 경우 사용자 정보 반환
    
    Returns:
    - 토큰이 유효한 경우: 사용자 정보
    - 토큰이 없거나 유효하지 않은 경우: 401 Unauthorized
    """
    return {
        "message": "Access Token 검증 성공"
    }


@router.post("/verify-token", response_model=VerifyTokenResponse)
async def verify_specific_token(
    token_data: VerifyTokenRequest,
    db: Session = Depends(get_db)
):
    """
    특정 토큰 검증 (직접 전달)
    
    Flow:
    1. Request Body에서 토큰 추출
    2. JWT 토큰 검증 (서명, 만료 시간)
    3. 사용자 존재 여부 확인
    4. 검증 결과 및 사용자 정보 반환
    
    Args:
    - token: 검증할 JWT Access Token
    
    Returns:
    - valid: 토큰 유효 여부
    - user: 사용자 정보 (유효한 경우)
    - message: 검증 결과 메시지
    """
    try:
        # 1. JWT 토큰 검증 (서명 및 만료 시간)
        payload = verify_token(token_data.token)
        
        if not payload:
            return VerifyTokenResponse(
                valid=False,
                user=None,
                message="유효하지 않은 토큰입니다."
            )
        
        # 2. 사용자 ID 추출
        user_id = payload.get("user_id")
        if not user_id:
            return VerifyTokenResponse(
                valid=False,
                user=None,
                message="토큰에 사용자 정보가 없습니다."
            )
        
        # 3. 사용자 존재 여부 확인
        user = UserRepository.get_by_id(db, user_id)
        if not user:
            return VerifyTokenResponse(
                valid=False,
                user=None,
                message="사용자를 찾을 수 없습니다."
            )
        
        # 4. 검증 성공
        return VerifyTokenResponse(
            valid=True,
            message="토큰 검증 성공"
        )
        
    except Exception as e:
        return VerifyTokenResponse(
            valid=False,
            message=f"토큰 검증 실패: {str(e)}"
        )


@router.post("/logout")
async def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db)
):
    """
    로그아웃
    
    1. Cookie에서 Refresh Token 추출
    2. DB에서 Refresh Token 삭제
    3. HttpOnly Cookie 삭제
    """
    # Refresh Token 삭제 (DB)
    refresh_token = request.cookies.get("refresh_token")
    if refresh_token:
        UserTokenRepository.delete_by_token(db, refresh_token)
    
    # Cookie 삭제
    response.delete_cookie(key="access_token", path="/")
    response.delete_cookie(key="refresh_token", path="/")
    
    return {"message": "로그아웃 성공"}


@router.patch("/setup-email", response_model=SetupEmailResponse)
async def setup_email(
    email_data: SetupEmailRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    이메일 설정/수정
    
    Flow:
    1. 현재 로그인한 사용자 확인 (JWT 토큰)
    2. 이메일 중복 확인
    3. 사용자 이메일 업데이트
    4. 업데이트된 이메일 반환
    """
    # 1. 이메일 중복 확인 (다른 사용자가 이미 사용 중인지)
    existing_user = UserRepository.get_by_email(db, email_data.email)
    
    if existing_user and existing_user.user_id != current_user.user_id:
        raise HTTPException(
            status_code=400,
            detail="이미 사용 중인 이메일입니다."
        )
    
    # 2. 이메일 업데이트
    updated_user = UserRepository.update_email(
        db=db,
        user_id=current_user.user_id,
        new_email=email_data.email
    )
    
    if not updated_user:
        raise HTTPException(
            status_code=500,
            detail="이메일 업데이트에 실패했습니다."
        )
    
    # 3. 응답
    return SetupEmailResponse(
        email=updated_user.email,
        message="이메일 설정 성공"
    )

@router.get("/users/me", response_model=UserResponse)
async def get_my_info(current_user: User = Depends(get_current_user)):
    """
    본인 정보 조회
    
    현재 로그인한 사용자의 정보를 반환합니다.
    """
    return UserResponse(
        user_id=current_user.user_id,
        email=current_user.email,
        name=current_user.name,
        nickname=current_user.nickname,
        language=current_user.language,
        profile_image=current_user.profile_image,
        social_provider=current_user.social_provider.value
    )


@router.get("/users/{user_id}", response_model=UserResponse)
async def get_user(user_id: int, db: Session = Depends(get_db)):
    """
    특정 사용자 정보 조회
    
    user_id로 사용자 정보를 조회합니다.
    """
    user = UserRepository.get_by_id(db, user_id)
    if not user:
        raise HTTPException(
            status_code=404, 
            detail="존재하지 않는 유저입니다."
        )
    return UserResponse(
        user_id=user.user_id,
        email=user.email,
        name=user.name,
        nickname=user.nickname,
        language=user.language,
        profile_image=user.profile_image,
        social_provider=user.social_provider.value
    )

@router.delete("/users/me")
async def delete_user(
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    user_id = current_user.user_id
    """
    회원 탈퇴 (Soft Delete)
    
    Flow:
    1. 현재 로그인한 사용자 확인 (JWT 토큰)
    2. 사용자 Soft Delete (is_deleted=True)
    3. Refresh Token 삭제
    4. Cookie 삭제 (로그아웃 처리)
    """
    # 1. 사용자 Soft Delete
    success = UserRepository.delete_by_id(db, current_user.user_id)

    if not success:
        raise HTTPException(
            status_code=404, 
            detail="존재하지 않는 유저입니다."
        )

    # friend 삭제
    UserRepository.delete_user_friends_by_user_id(db=db, user_id=user_id)
    
    # 2. Refresh Token 삭제
    UserTokenRepository.delete_all_user_tokens(db, current_user.user_id)

    # 3. Cookie 삭제
    response.delete_cookie(key="access_token", path="/")
    response.delete_cookie(key="refresh_token", path="/")

    # 4. user delete 이벤트 발행
    await send_kafka_message("user-events-topic", {
        "event": "user_deleted",
        "user_id": user_id
    })
    
    return {"message": "회원 탈퇴가 완료되었습니다."}

@router.patch("/users/me", response_model=UserResponse)
async def update_user(
    request: Request,
    current_user: User = Depends(get_current_user), 
    db: Session = Depends(get_db)
):
    """
    본인 정보 수정 (단일 엔드포인트)
    - JSON(application/json): { email, nickname, language, profile_image(optional URL) }
    - Multipart(form-data): fields(email, nickname, language) + file(옵션)
    - 파일이 제공되면 검증/저장/URL생성 및 기존 파일 삭제까지 처리
    """
    content_type = request.headers.get("content-type", "").lower()

    email = nickname = language = None
    new_profile_url = None

    if content_type.startswith("multipart/form-data"):
        form = await request.form()
        email = form.get("email") or None
        nickname = form.get("nickname") or None
        language = form.get("language") or None

        upload = form.get("file")
        if upload and hasattr(upload, "filename") and upload.filename:
            filename = upload.filename or ""
            if "." not in filename:
                raise HTTPException(status_code=400, detail="유효한 파일명이 아닙니다.")
            ext = filename.rsplit(".", 1)[-1].lower()
            if ext not in settings.ALLOWED_IMAGE_EXT:
                raise HTTPException(status_code=400, detail="허용되지 않는 확장자입니다.")
            # Starlette UploadFile에서 content_type 접근
            if not upload.content_type or not upload.content_type.startswith("image/"):
                raise HTTPException(status_code=400, detail="이미지 파일만 업로드할 수 있습니다.")

            content = await upload.read()
            max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
            if len(content) > max_bytes:
                raise HTTPException(status_code=400, detail=f"파일 크기가 {settings.MAX_UPLOAD_SIZE_MB}MB를 초과합니다.")

            user_dir = Path(settings.AVATAR_DIR) / str(current_user.user_id)
            user_dir.mkdir(parents=True, exist_ok=True)
            new_name = f"{uuid4().hex}.{ext}"
            save_path = user_dir / new_name

            # 이전 파일 삭제 (동일 베이스 URL일 때)
            old_url = current_user.profile_image
            if old_url and isinstance(old_url, str) and old_url.startswith(settings.AVATAR_BASE_URL.rstrip("/")):
                try:
                    relative = old_url.replace(settings.AVATAR_BASE_URL.rstrip("/"), "").lstrip("/")
                    old_path = Path(settings.AVATAR_DIR) / relative
                    if old_path.is_file():
                        old_path.unlink(missing_ok=True)
                except Exception:
                    pass

            with open(save_path, "wb") as f:
                f.write(content)

            new_profile_url = f"{settings.AVATAR_BASE_URL.rstrip('/')}/{current_user.user_id}/{new_name}"

    else:
        # JSON 본문 처리 (기존 호환)
        try:
            body = await request.json()
        except Exception:
            body = {}
        data = UpdateUserRequest(**body)
        email = data.email
        nickname = data.nickname
        language = data.language
        new_profile_url = data.profile_image

    # 최소 하나의 변경이 있어야 함
    if not any([email, nickname, language, new_profile_url]):
        raise HTTPException(status_code=400, detail="수정할 정보를 입력해주세요.")

    # 이메일 중복 체크
    if email:
        existing_user = UserRepository.get_by_email(db, email)
        if existing_user and existing_user.user_id != current_user.user_id:
            raise HTTPException(status_code=400, detail="이미 사용 중인 이메일입니다.")

    updated_user = UserRepository.update_by_id(
        db=db,
        user_id=current_user.user_id,
        email=email,
        nickname=nickname,
        language=language,
        profile_image=new_profile_url
    )
    if not updated_user:
        raise HTTPException(status_code=404, detail="존재하지 않는 유저입니다.")

    # kafka에 update 메시지 발행
    await send_kafka_message("user-events-topic", {
        "event": "user_updated",
        "user_id": updated_user.user_id,
        "email": updated_user.email,
        "name": updated_user.name,
        "nickname": updated_user.nickname,
        "language": updated_user.language,
        "profile_image": updated_user.profile_image,
        "social_provider": updated_user.social_provider,
    })

    return UserResponse(
        user_id=updated_user.user_id,
        email=updated_user.email,
        name=updated_user.name,
        nickname=updated_user.nickname,
        language=updated_user.language,
        profile_image=updated_user.profile_image,
        social_provider=updated_user.social_provider.value
    )
