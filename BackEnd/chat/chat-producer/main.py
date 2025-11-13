"""
채팅 서비스 Producer - FastAPI + Socket.IO + Kafka
==================================================

이 서비스는 실시간 채팅 기능을 제공하는 Producer 서비스입니다.

주요 기능:
1. Socket.IO 기반 실시간 채팅
2. Kafka를 통한 메시지 전송
3. 채팅방 관리
4. 사용자 연결 관리

포트: 8001
Socket.IO: http://localhost:8001/socket.io/
API: http://localhost:8001/chat/*
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from routers import chat, canvas
from services.socketio_service import sio, socketio_service
from core.config import lifespan
import uvicorn
import sys
from pathlib import Path
import socketio

# BackEnd 디렉토리를 Python 경로에 추가
project_root = Path(__file__).parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

# FastAPI 앱 생성
app = FastAPI(
    title="Chat Service Producer",
    description="실시간 채팅 서비스 - Socket.IO + Kafka 기반",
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


# 라우터 등록
app.include_router(chat.router, prefix="/api/chat")
app.include_router(canvas.router, prefix="/api/canvas")

# 정적 파일 서빙 (테스트 페이지)
try:
    static_dir = Path(__file__).parent / "static"
    if static_dir.exists():
        app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")
        
        # 테스트 페이지 라우트
        @app.get("/test")
        async def test_page():
            """채팅 테스트 페이지"""
            from fastapi.responses import FileResponse
            test_file = static_dir / "test.html"
            if test_file.exists():
                return FileResponse(test_file)
            return {"message": "테스트 페이지를 찾을 수 없습니다. static/test.html 파일을 확인하세요."}
        
        @app.get("/test-group-chat")
        async def test_group_chat_page():
            """그룹 채팅방 생성 테스트 페이지"""
            from fastapi.responses import FileResponse
            test_file = static_dir / "test-group-chat.html"
            if test_file.exists():
                return FileResponse(test_file)
            return {"message": "테스트 페이지를 찾을 수 없습니다. static/test-group-chat.html 파일을 확인하세요."}
        
        @app.get("/test-schedule-notification")
        async def test_schedule_notification_page():
            """스케줄 알림 테스트 페이지"""
            from fastapi.responses import FileResponse
            test_file = static_dir / "test-schedule-notification.html"
            if test_file.exists():
                return FileResponse(test_file)
            return {"message": "테스트 페이지를 찾을 수 없습니다. static/test-schedule-notification.html 파일을 확인하세요."}
except Exception as e:
    pass  # static 디렉토리가 없어도 계속 진행

# Socket.IO를 특정 경로에만 마운트 (FastAPI 앱은 그대로 사용)
# Socket.IO는 /socket.io/ 경로에서만 동작하도록 설정
app.mount("/socket.io", socketio.ASGIApp(sio))

# 최종 앱은 FastAPI 앱 사용 (Socket.IO는 /socket.io 경로에만 마운트됨)
socketio_app = app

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
    
    import os
    import platform
    
    # Windows에서는 reload 기능이 제대로 작동하지 않으므로 비활성화
    # Linux/Mac에서는 reload 활성화 가능
    use_reload = os.getenv("UVICORN_RELOAD", "false").lower() == "true"
    if platform.system() == "Windows":
        use_reload = False
    
    uvicorn.run(
        "main:socketio_app",
        host="0.0.0.0",
        port=8001,
        reload=use_reload,
        log_level="info"
    )
