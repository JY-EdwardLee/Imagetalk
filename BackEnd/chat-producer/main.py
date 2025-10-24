"""
채팅 서비스 Producer - FastAPI + WebSocket + Kafka
================================================

이 서비스는 실시간 채팅 기능을 제공하는 Producer 서비스입니다.

주요 기능:
1. 웹소켓 기반 실시간 채팅
2. Kafka를 통한 메시지 전송
3. 채팅방 관리
4. 사용자 연결 관리

포트: 8001
WebSocket: ws://localhost:8001/ws
API: http://localhost:8001/api/chat/*
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from routers import chat, websocket
from core.config import lifespan
import uvicorn

# FastAPI 앱 생성
app = FastAPI(
    title="Chat Service Producer",
    description="실시간 채팅 서비스 - 웹소켓 + Kafka 기반",
    version="1.0.0",
    lifespan=lifespan
)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 실제 운영에서는 특정 도메인으로 제한
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 정적 파일 서빙 (HTML, CSS, JS 파일)
app.mount("/static", StaticFiles(directory="."), name="static")

# 테스트 HTML 페이지 직접 서빙
@app.get("/test_websocket.html", response_class=HTMLResponse)
async def get_test_page():
    """WebSocket 테스트 페이지"""
    with open("test_websocket.html", "r", encoding="utf-8") as f:
        content = f.read()
    return HTMLResponse(content=content)

# 라우터 등록
app.include_router(chat.router, prefix="/chat")
app.include_router(websocket.router)

if __name__ == "__main__":
    """
    채팅 서비스 Producer 실행
    포트: 8001
    """
    # print("🚀 채팅 서비스 Producer 시작 중...")
    # print("📍 서비스 정보:")
    # print(f"   - URL: http://localhost:8001")
    # print(f"   - WebSocket: ws://localhost:8001/ws")
    # print(f"   - API: http://localhost:8001/api/chat/*")
    # print(f"   - Kafka Broker: localhost:9092")
    # print(f"   - Kafka Topics: chat-messages, user-events, system-events")
    # print("\n🔗 테스트 URL:")
    # print("   - http://localhost:8001/ (서비스 상태)")
    # print("   - http://localhost:8001/health (헬스 체크)")
    # print("   - http://localhost:8001/api/chat/rooms (채팅방 목록)")
    # print("\n💬 웹소켓 연결 예시:")
    # print("   ws://localhost:8001/ws?user_id=123&project_id=456")
    # print("\n⚠️  주의사항:")
    # print("   - Kafka 서버가 실행 중이어야 합니다.")
    # print("   - 채팅방당 최대 10명까지 입장 가능합니다.")
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8001,
        reload=True,
        log_level="info"
    )
