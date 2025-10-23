from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api import auth_router
from config import settings


app = FastAPI(
    title="Auth Service",
    description="인증 및 사용자 관리 서비스",
    version="1.0.0"
)

# CORS 설정 (HttpOnly Cookie 사용)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,  # Cookie 전송 허용 (필수!)
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Set-Cookie"]  # Cookie 헤더 노출
)

# 라우터 등록
app.include_router(auth_router, prefix="/auth", tags=["auth"])


@app.get("/")
async def root():
    return {"message": "Auth Service is running"}


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )
