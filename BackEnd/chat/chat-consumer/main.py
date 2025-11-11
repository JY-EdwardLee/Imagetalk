"""
채팅 소비자 서비스 - Kafka 메시지 처리
====================================

이 서비스는 Kafka에서 메시지를 받아서 처리하는 소비자입니다.

주요 기능:
1. Kafka 메시지 수신
2. 메시지 저장 (MySQL)
3. 캐시 업데이트 (Redis)
4. 알림 처리

포트: 8002
역할: 백그라운드 메시지 처리
"""

from fastapi import FastAPI
from core.config import lifespan
from routers import consumer
import sys
from pathlib import Path

# BackEnd 디렉토리를 Python 경로에 추가
project_root = Path(__file__).parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

# FastAPI 애플리케이션 생성
app = FastAPI(
    title="Chat Consumer Service",
    description="Kafka 메시지 소비자 - 백그라운드 메시지 처리",
    version="1.0.0",
    lifespan=lifespan
)

# 라우터 등록
app.include_router(consumer.router, prefix="/consumer")

if __name__ == "__main__":
    import uvicorn
    import platform
    
    # print("🚀 채팅 소비자 서비스 시작 중...")
    # print("📡 포트: 8002")
    # print("🔗 API 문서: http://localhost:8002/docs")
    # print("⚠️  주의: 이 서비스는 백그라운드에서 실행됩니다.")
    
    # Windows에서 reload는 multiprocessing 문제를 일으킬 수 있으므로 비활성화
    is_windows = platform.system() == "Windows"
    enable_reload = not is_windows
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8002,
        reload=enable_reload,
        log_level="info"
    )
