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
