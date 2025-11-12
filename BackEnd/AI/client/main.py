from fastapi import FastAPI
from api.routes import ai
from fastapi.middleware.cors import CORSMiddleware

# FastAPI 인스턴스 생성
app = FastAPI(
    title="Schedule AI",
    description="Schedule AI API",
    version="1.0.0",
    docs_url="/api/ai/docs",
    redoc_url="/api/ai/redoc",
    openapi_url="/api/ai/openapi.json",
)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# health check
@app.get("/api/ai/health/")
def health_check():
    return {"status": "ok"}

# API 라우트 등록
app.include_router(ai.router, prefix="/api/ai")
app.include_router(ai.router, prefix="/api/translate")
