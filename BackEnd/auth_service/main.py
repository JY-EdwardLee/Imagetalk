from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os
from pathlib import Path
from api import auth_router, friend_router, notification_router
# 두 가지 실행 환경을 모두 지원하는 조건부 import
try:
    # auth_service 폴더에서 직접 실행할 때
    from config import settings
except ImportError:
    # BackEnd 폴더에서 alembic 등으로 실행할 때
    from auth_service.config import settings


app = FastAPI(
    title="Auth Service",
    description="인증 및 사용자 관리 서비스",
    version="1.0.0",
    docs_url="/api/auth/docs",
    redoc_url="/api/auth/redoc",
    openapi_url="/api/auth/openapi.json"
)

# CORS 설정 (HttpOnly Cookie 사용)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,  # Cookie 전송 허용 
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Set-Cookie"]  # Cookie 헤더 노출
)

# 라우터 등록 (경로)
app.include_router(auth_router, prefix="/api/auth", tags=["auth"])
app.include_router(friend_router, prefix="/api/auth/friends", tags=["friends"])
app.include_router(notification_router, prefix="/api/auth/notifications", tags=["notifications"])

# 정적 파일 서빙 (아바타)
avatar_dir = Path(settings.AVATAR_DIR)
avatar_dir.mkdir(parents=True, exist_ok=True)
app.mount("/api/auth/static/avatars", StaticFiles(directory=str(avatar_dir)), name="avatars")

# 정적 파일 서빙 (테스트 페이지)
static_dir = Path(__file__).parent / "static"
static_dir.mkdir(parents=True, exist_ok=True)
app.mount("/api/auth/static", StaticFiles(directory=str(static_dir)), name="static")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )